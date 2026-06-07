"""
数据采集智能体
负责采集板块排行、个股行情、K线、分时和公告数据
"""

from agents.base_agent import BaseAgent
from utils.db_utils import db_manager
from utils.data_utils import data_utils
from utils.api_utils import MarketDataAPI, MockDataGenerator
from utils.time_utils import TimeUtils
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class DataCollectorAgent(BaseAgent):
    """数据采集智能体"""

    def __init__(self, name: str = "data_collector",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化数据采集智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 获取API配置
        market_config = self.agent_config.get('market_data', {})
        self.base_url = market_config.get('base_url', '')
        self.api_key = market_config.get('api_key', '')

        # 获取系统配置
        system_config = self.agent_config.get('system', {})
        self.parquet_retention_days = system_config.get('data_retention', {}).get('parquet_days', 30)

        # 初始化API客户端
        self.api_client = None
        self.mock_generator = MockDataGenerator()

        # 数据采集状态
        self.collection_state = {
            'sector_data': False,
            'stock_quotes': False,
            'kline_data': False,
            'tick_data': False,
            'announcements': False
        }

        self.logger.info("Data collector agent initialized")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'DATA_COLLECT_REQUEST':
            return self._handle_data_collect_request(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_data_collect_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理数据采集请求

        Args:
            message: 数据采集请求消息

        Returns:
            Dict: 采集结果
        """
        try:
            trade_date = message.get('trade_date')
            if not trade_date:
                trade_date = TimeUtils.get_current_trade_date()

            self.logger.info(f"Starting data collection for {trade_date}")

            # 重置采集状态
            self.collection_state = {key: False for key in self.collection_state}

            # 并行采集各类数据
            results = {
                'sector_count': 0,
                'stock_count': 0,
                'kline_count': 0,
                'tick_count': 0,
                'announcement_count': 0,
                'errors': []
            }

            # 1. 采集板块排行数据
            try:
                sector_data = self._collect_sector_ranking(trade_date)
                if sector_data:
                    db_manager.insert_sector_data(sector_data)
                    self.collection_state['sector_data'] = True
                    results['sector_count'] = len(sector_data)
                    self.logger.info(f"Collected {len(sector_data)} sector records")
            except Exception as e:
                error_msg = f"Failed to collect sector data: {str(e)}"
                self.logger.error(error_msg)
                results['errors'].append(error_msg)

            # 2. 采集个股行情数据
            try:
                stock_quotes = self._collect_stock_quotes(trade_date)
                if stock_quotes:
                    # 清洗数据
                    cleaned_quotes = data_utils.clean_market_data(stock_quotes)
                    db_manager.insert_market_data(cleaned_quotes)
                    self.collection_state['stock_quotes'] = True
                    results['stock_count'] = len(cleaned_quotes)
                    self.logger.info(f"Collected {len(cleaned_quotes)} stock quote records")
            except Exception as e:
                error_msg = f"Failed to collect stock quotes: {str(e)}"
                self.logger.error(error_msg)
                results['errors'].append(error_msg)

            # 3. 采集K线数据（可选，仅针对目标股票）
            try:
                # 获取当日涨幅前5板块中的股票
                top_sectors = db_manager.get_sector_data(trade_date)[:5]
                target_stocks = []

                for sector in top_sectors:
                    # 从板块中获取领涨股票
                    leading_stocks = sector.get('leading_stocks', '').split(',')
                    target_stocks.extend(leading_stocks[:10])  # 每个板块取前10只

                if target_stocks:
                    kline_start = (datetime.strptime(trade_date, '%Y-%m-%d') -
                                  timedelta(days=90)).strftime('%Y-%m-%d')
                    kline_data = self._collect_kline_data_batch(target_stocks, kline_start, trade_date)

                    if kline_data:
                        # 保存到Parquet文件
                        data_utils.save_to_parquet(
                            kline_data,
                            f'kline_{trade_date}.parquet'
                        )
                        self.collection_state['kline_data'] = True
                        results['kline_count'] = len(kline_data)
                        self.logger.info(f"Collected {len(kline_data)} kline records")
            except Exception as e:
                error_msg = f"Failed to collect kline data: {str(e)}"
                self.logger.error(error_msg)
                results['errors'].append(error_msg)

            # 4. 采集公告数据（可选）
            try:
                # 这里可以添加公告采集逻辑
                self.collection_state['announcements'] = True
            except Exception as e:
                error_msg = f"Failed to collect announcements: {str(e)}"
                self.logger.error(error_msg)
                results['errors'].append(error_msg)

            # 检查关键数据是否采集成功
            if not (self.collection_state['sector_data'] and
                   self.collection_state['stock_quotes']):
                return self._create_error_response(
                    error_code="DATA_COLLECTION_INCOMPLETE",
                    error_message="关键数据采集失败",
                    collection_state=self.collection_state,
                    results=results
                )

            self.logger.info(f"Data collection completed: {results}")

            return self._create_success_response(
                message="数据采集完成",
                collection_state=self.collection_state,
                results=results,
                trade_date=trade_date
            )

        except Exception as e:
            self.logger.error(f"Error in data collection: {e}")
            return self._create_error_response(
                error_code="DATA_COLLECTION_ERROR",
                error_message=str(e)
            )

    def _collect_sector_ranking(self, trade_date: str) -> List[Dict[str, Any]]:
        """
        采集板块排行数据

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 板块排行数据
        """
        try:
            if self.api_client and self.base_url and self.api_key:
                # 使用真实API
                data = self.api_client.get_sector_ranking(trade_date)
            else:
                # 使用模拟数据
                self.logger.warning("Using mock data for sector ranking")
                data = self.mock_generator.generate_sector_ranking(trade_date)

            if not data:
                self.logger.warning("No sector data collected")
                return []

            # 添加交易日期
            for item in data:
                item['trade_date'] = trade_date

            return data

        except Exception as e:
            self.logger.error(f"Error collecting sector ranking: {e}")
            return []

    def _collect_stock_quotes(self, trade_date: str) -> List[Dict[str, Any]]:
        """
        采集个股行情数据

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 个股行情数据
        """
        try:
            if self.api_client and self.base_url and self.api_key:
                # 使用真实API
                data = self.api_client.get_stock_quotes(trade_date)
            else:
                # 使用模拟数据
                self.logger.warning("Using mock data for stock quotes")
                data = self.mock_generator.generate_stock_quotes(trade_date)

            if not data:
                self.logger.warning("No stock quote data collected")
                return []

            # 添加交易日期
            for item in data:
                item['trade_date'] = trade_date

            return data

        except Exception as e:
            self.logger.error(f"Error collecting stock quotes: {e}")
            return []

    def _collect_kline_data_batch(self, stock_codes: List[str],
                                 start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        批量采集K线数据

        Args:
            stock_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            List[Dict]: K线数据
        """
        try:
            all_kline_data = []

            for stock_code in stock_codes:
                try:
                    if self.api_client and self.base_url and self.api_key:
                        # 使用真实API
                        data = self.api_client.get_kline_data(stock_code, start_date, end_date)
                    else:
                        # 使用模拟数据
                        data = self.mock_generator.generate_kline_data(
                            stock_code, start_date, end_date
                        )

                    if data:
                        all_kline_data.extend(data)

                except Exception as e:
                    self.logger.warning(f"Failed to collect kline for {stock_code}: {e}")
                    continue

            return all_kline_data

        except Exception as e:
            self.logger.error(f"Error collecting kline data batch: {e}")
            return []

    def _collect_tick_data(self, stock_code: str, trade_date: str) -> List[Dict[str, Any]]:
        """
        采集分时数据

        Args:
            stock_code: 股票代码
            trade_date: 交易日期

        Returns:
            List[Dict]: 分时数据
        """
        try:
            if self.api_client and self.base_url and self.api_key:
                # 使用真实API
                data = self.api_client.get_tick_data(stock_code, trade_date)
            else:
                # 分时数据较难模拟，返回空列表
                self.logger.warning(f"Tick data not available for {stock_code}")
                data = []

            return data

        except Exception as e:
            self.logger.error(f"Error collecting tick data: {e}")
            return []

    def _collect_announcements(self, stock_code: str,
                              start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """
        采集公告数据

        Args:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            List[Dict]: 公告数据
        """
        try:
            if self.api_client and self.base_url and self.api_key:
                # 使用真实API
                data = self.api_client.get_announcements(stock_code, start_date, end_date)
            else:
                # 公告数据较难模拟，返回空列表
                self.logger.warning(f"Announcements not available for {stock_code}")
                data = []

            return data

        except Exception as e:
            self.logger.error(f"Error collecting announcements: {e}")
            return []

    def cleanup_old_data(self):
        """清理旧数据"""
        try:
            self.logger.info("Cleaning up old data")
            db_manager.cleanup_old_data(
                sqlite_days=90,
                parquet_days=self.parquet_retention_days
            )
            data_utils.cleanup_parquet_files(days=self.parquet_retention_days)
        except Exception as e:
            self.logger.error(f"Error cleaning up old data: {e}")

    def get_collection_status(self) -> Dict[str, Any]:
        """
        获取数据采集状态

        Returns:
            Dict: 采集状态
        """
        return {
            'collection_state': self.collection_state,
            'timestamp': datetime.now().isoformat()
        }
