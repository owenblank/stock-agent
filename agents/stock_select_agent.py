"""
选股策略智能体
严格执行SDD十大选股步骤
"""

from agents.base_agent import BaseAgent
from utils.db_utils import db_manager
from utils.data_utils import data_utils
from utils.time_utils import TimeUtils
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class StockSelectAgent(BaseAgent):
    """选股策略智能体"""

    def __init__(self, name: str = "stock_selector",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化选股智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 获取策略配置
        strategy_config = self.agent_config.get('strategy', {})
        self.price_change_config = strategy_config.get('price_change', {})
        self.volume_ratio_config = strategy_config.get('volume_ratio', {})
        self.turnover_config = strategy_config.get('turnover_rate', {})
        self.circulating_cap_config = strategy_config.get('circulating_cap', {})
        self.ma_periods = strategy_config.get('ma_periods', [5, 10, 20, 60])

        # 获取市场环境配置
        market_env_config = self.agent_config.get('market_environment', {})
        self.market_type_threshold = market_env_config.get('market_type_threshold', {})
        self.sector_heat_config = market_env_config.get('sector_heat', {})

        # 获取黑名单配置
        blacklist_config = self.agent_config.get('blacklist', {})
        self.st_rules = blacklist_config.get('st_rules', [])
        self.new_stock_days = blacklist_config.get('new_stock_days', 30)
        self.limit_rules = blacklist_config.get('limit_rules', {})
        self.announcement_keywords = blacklist_config.get('announcement_keywords', [])

        # 选股结果
        self.selected_stocks = []
        self.filter_details = {}

        self.logger.info("Stock selector agent initialized")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'STOCK_SELECT_REQUEST':
            return self._handle_stock_select_request(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_stock_select_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理选股请求

        Args:
            message: 选股请求消息

        Returns:
            Dict: 选股结果
        """
        try:
            trade_date = message.get('trade_date')
            if not trade_date:
                trade_date = TimeUtils.get_current_trade_date()

            self.logger.info(f"Starting stock selection for {trade_date}")

            # 重置选股结果
            self.selected_stocks = []
            self.filter_details = {}

            # 识别市场环境
            market_env = self._identify_market_environment(trade_date)
            self.filter_details['market_environment'] = market_env

            # 获取市场数据
            market_data = db_manager.get_market_data(trade_date)
            if not market_data:
                return self._create_error_response(
                    error_code="NO_MARKET_DATA",
                    error_message="没有可用的市场数据"
                )

            self.filter_details['initial_count'] = len(market_data)

            # 严格执行SDD十大步骤
            stocks = market_data

            # 前置条件：锁定当日涨幅前5板块，剔除冷门板块
            stocks = self._pre_filter_by_sector(stocks, trade_date)
            self.filter_details['after_sector_filter'] = len(stocks)

            # 步骤1: 涨幅筛选
            stocks = self._filter_by_price_change(stocks, market_env)
            self.filter_details['after_price_change'] = len(stocks)

            # 步骤2: 量比筛选
            stocks = self._filter_by_volume_ratio(stocks)
            self.filter_details['after_volume_ratio'] = len(stocks)

            # 步骤3: 换手率筛选
            stocks = self._filter_by_turnover_rate(stocks)
            self.filter_details['after_turnover_rate'] = len(stocks)

            # 步骤4: 流通市值筛选
            stocks = self._filter_by_circulating_cap(stocks, market_env)
            self.filter_details['after_circulating_cap'] = len(stocks)

            # 步骤5: 持续放量验证
            stocks = self._filter_by_volume_surge(stocks, trade_date)
            self.filter_details['after_volume_surge'] = len(stocks)

            # 步骤6: K线形态筛选
            stocks = self._filter_by_ma_alignment(stocks, trade_date)
            self.filter_details['after_ma_alignment'] = len(stocks)

            # 步骤7: 买点判定
            stocks = self._evaluate_buy_signals(stocks, trade_date)
            self.filter_details['after_buy_signal'] = len(stocks)

            # 步骤8: 卖出规则（生成建议）
            stocks = self._generate_sell_rules(stocks)
            self.filter_details['after_sell_rules'] = len(stocks)

            # 步骤9: 资金管理
            stocks = self._calculate_position_sizes(stocks)
            self.filter_details['after_position_calc'] = len(stocks)

            # 步骤10: 黑名单筛选
            stocks = self._filter_by_blacklist(stocks, trade_date)
            self.filter_details['after_blacklist'] = len(stocks)

            # 最终选股结果
            self.selected_stocks = stocks

            self.logger.info(f"Stock selection completed: {len(stocks)} stocks selected")

            return self._create_success_response(
                message="选股完成",
                selected_count=len(stocks),
                selected_stocks=stocks,
                filter_details=self.filter_details,
                market_environment=market_env,
                trade_date=trade_date
            )

        except Exception as e:
            self.logger.error(f"Error in stock selection: {e}")
            return self._create_error_response(
                error_code="STOCK_SELECTION_ERROR",
                error_message=str(e)
            )

    def _identify_market_environment(self, trade_date: str) -> str:
        """
        识别市场环境

        Args:
            trade_date: 交易日期

        Returns:
            str: 市场类型（bull/bear/neutral）
        """
        try:
            market_data = db_manager.get_market_data(trade_date)
            return data_utils.identify_market_environment(market_data, self.market_type_threshold)
        except Exception as e:
            self.logger.error(f"Error identifying market environment: {e}")
            return 'neutral'

    def _pre_filter_by_sector(self, stocks: List[Dict[str, Any]],
                              trade_date: str) -> List[Dict[str, Any]]:
        """
        前置条件：按板块筛选

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            # 获取涨幅前5板块
            sectors = db_manager.get_sector_data(trade_date)
            top_sectors = sectors[:self.sector_heat_config.get('top_sector_count', 5)]

            # 构建板块股票集合
            sector_stocks = set()
            for sector in top_sectors:
                leading_stocks = sector.get('leading_stocks', '')
                if leading_stocks:
                    # 假设leading_stocks是逗号分隔的股票代码
                    sector_stocks.update(leading_stocks.split(','))

            # 筛选属于热门板块的股票
            filtered_stocks = [s for s in stocks if s.get('stock_code') in sector_stocks]

            self.logger.info(f"Sector filter: {len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in sector filter: {e}")
            return stocks

    def _filter_by_price_change(self, stocks: List[Dict[str, Any]],
                                market_env: str) -> List[Dict[str, Any]]:
        """
        步骤1: 涨幅筛选

        Args:
            stocks: 股票列表
            market_env: 市场环境

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            # 根据市场环境选择涨幅区间
            if market_env == 'bull':
                min_change, max_change = self.price_change_config.get('bull_market', [2.0, 6.0])
            elif market_env == 'bear':
                min_change, max_change = self.price_change_config.get('bear_market', [2.0, 4.0])
            else:
                min_change, max_change = self.price_change_config.get('neutral_market', [3.0, 5.0])

            filtered_stocks = [
                s for s in stocks
                if min_change <= s.get('price_change_pct', 0) <= max_change
            ]

            self.logger.info(f"Price change filter ({min_change}-{max_change}%): "
                          f"{len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in price change filter: {e}")
            return stocks

    def _filter_by_volume_ratio(self, stocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        步骤2: 量比筛选

        Args:
            stocks: 股票列表

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            min_ratio = self.volume_ratio_config.get('min', 1.5)
            max_ratio = self.volume_ratio_config.get('max', 3.0)
            exclude_threshold = self.volume_ratio_config.get('exclude_threshold', 5.0)

            filtered_stocks = [
                s for s in stocks
                if (min_ratio <= s.get('volume_ratio', 0) <= max_ratio and
                    s.get('volume_ratio', 0) < exclude_threshold)
            ]

            self.logger.info(f"Volume ratio filter ({min_ratio}-{max_ratio}, <{exclude_threshold}): "
                          f"{len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in volume ratio filter: {e}")
            return stocks

    def _filter_by_turnover_rate(self, stocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        步骤3: 换手率筛选

        Args:
            stocks: 股票列表

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            filtered_stocks = []

            for stock in stocks:
                circulating_cap = stock.get('circulating_cap', 0)
                turnover_rate = stock.get('turnover_rate', 0)

                # 根据市值选择换手率区间
                if 50 <= circulating_cap < 100:
                    min_rate, max_rate = self.turnover_config.get('market_cap_50_100', [5.0, 12.0])
                elif 100 <= circulating_cap <= 200:
                    min_rate, max_rate = self.turnover_config.get('market_cap_100_200', [3.0, 8.0])
                else:
                    # 其他市值范围使用默认值
                    min_rate, max_rate = 3.0, 10.0

                if min_rate <= turnover_rate <= max_rate:
                    filtered_stocks.append(stock)

            self.logger.info(f"Turnover rate filter: {len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in turnover rate filter: {e}")
            return stocks

    def _filter_by_circulating_cap(self, stocks: List[Dict[str, Any]],
                                  market_env: str) -> List[Dict[str, Any]]:
        """
        步骤4: 流通市值筛选

        Args:
            stocks: 股票列表
            market_env: 市场环境

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            # 根据市场环境调整市值区间
            min_cap = self.circulating_cap_config.get('min', 50)

            if market_env == 'bull':
                max_cap = self.circulating_cap_config.get('bull_max', 300)
            elif market_env == 'bear':
                max_cap = self.circulating_cap_config.get('bear_min', 80)
                min_cap = max(min_cap, max_cap)  # 熊市提高下限
            else:
                max_cap = self.circulating_cap_config.get('max', 200)

            filtered_stocks = [
                s for s in stocks
                if min_cap <= s.get('circulating_cap', 0) <= max_cap
            ]

            self.logger.info(f"Circulating cap filter ({min_cap}-{max_cap}亿): "
                          f"{len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in circulating cap filter: {e}")
            return stocks

    def _filter_by_volume_surge(self, stocks: List[Dict[str, Any]],
                               trade_date: str) -> List[Dict[str, Any]]:
        """
        步骤5: 持续放量验证

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            filtered_stocks = []

            for stock in stocks:
                stock_code = stock.get('stock_code')

                # 获取K线数据验证放量
                try:
                    # 从Parquet文件读取K线数据
                    kline_data = data_utils.read_from_parquet(f'kline_{trade_date}.parquet')

                    if kline_data:
                        stock_klines = [k for k in kline_data if k.get('stock_code') == stock_code]

                        if stock_klines and data_utils.check_volume_surge(stock_klines):
                            filtered_stocks.append(stock)
                except Exception as e:
                    self.logger.warning(f"Error checking volume surge for {stock_code}: {e}")
                    # 如果无法验证，暂时保留
                    filtered_stocks.append(stock)

            self.logger.info(f"Volume surge filter: {len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in volume surge filter: {e}")
            return stocks

    def _filter_by_ma_alignment(self, stocks: List[Dict[str, Any]],
                               trade_date: str) -> List[Dict[str, Any]]:
        """
        步骤6: K线形态筛选（均线多头排列）

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            filtered_stocks = []

            for stock in stocks:
                stock_code = stock.get('stock_code')

                try:
                    # 从Parquet文件读取K线数据
                    kline_data = data_utils.read_from_parquet(f'kline_{trade_date}.parquet')

                    if kline_data:
                        stock_klines = [k for k in kline_data if k.get('stock_code') == stock_code]

                        if stock_klines and data_utils.filter_by_ma_alignment(stock_klines, self.ma_periods):
                            filtered_stocks.append(stock)
                except Exception as e:
                    self.logger.warning(f"Error checking MA alignment for {stock_code}: {e}")
                    # 如果无法验证，暂时保留
                    filtered_stocks.append(stock)

            self.logger.info(f"MA alignment filter: {len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in MA alignment filter: {e}")
            return stocks

    def _evaluate_buy_signals(self, stocks: List[Dict[str, Any]],
                             trade_date: str) -> List[Dict[str, Any]]:
        """
        步骤7: 买点判定

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            List[Dict]: 添加买点信息的股票列表
        """
        try:
            for stock in stocks:
                stock_code = stock.get('stock_code')
                current_price = stock.get('current_price', 0)

                try:
                    # 从Parquet文件读取K线数据
                    kline_data = data_utils.read_from_parquet(f'kline_{trade_date}.parquet')

                    if kline_data:
                        stock_klines = [k for k in kline_data if k.get('stock_code') == stock_code]

                        if stock_klines:
                            buy_signal, description = data_utils.check_buy_signal(
                                current_price, stock_klines
                            )
                            stock['buy_signal'] = buy_signal
                            stock['buy_signal_desc'] = description
                        else:
                            stock['buy_signal'] = 'normal'
                            stock['buy_signal_desc'] = '无K线数据'
                    else:
                        stock['buy_signal'] = 'normal'
                        stock['buy_signal_desc'] = '无K线数据'

                except Exception as e:
                    self.logger.warning(f"Error evaluating buy signal for {stock_code}: {e}")
                    stock['buy_signal'] = 'normal'
                    stock['buy_signal_desc'] = '评估失败'

            return stocks

        except Exception as e:
            self.logger.error(f"Error in buy signal evaluation: {e}")
            return stocks

    def _generate_sell_rules(self, stocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        步骤8: 卖出规则生成

        Args:
            stocks: 股票列表

        Returns:
            List[Dict]: 添加卖出规则的股票列表
        """
        try:
            position_config = self.agent_config.get('strategy', {}).get('position', {})
            max_hold_days = position_config.get('max_hold_days', 2)

            for stock in stocks:
                current_price = stock.get('current_price', 0)

                # 计算止盈价格
                take_profit_levels = []
                for level in [0.03, 0.05, 0.08]:
                    take_profit_levels.append(round(current_price * (1 + level), 2))

                # 计算止损价格
                stop_loss_price = round(current_price * 0.97, 2)  # 3%止损

                stock['take_profit_prices'] = take_profit_levels
                stock['stop_loss_price'] = stop_loss_price
                stock['max_hold_days'] = max_hold_days
                stock['exit_rules'] = {
                    'take_profit_3pct': take_profit_levels[0],
                    'take_profit_5pct': take_profit_levels[1],
                    'take_profit_8pct': take_profit_levels[2],
                    'stop_loss_3pct': stop_loss_price,
                    'max_days': max_hold_days
                }

            return stocks

        except Exception as e:
            self.logger.error(f"Error generating sell rules: {e}")
            return stocks

    def _calculate_position_sizes(self, stocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        步骤9: 资金管理

        Args:
            stocks: 股票列表

        Returns:
            List[Dict]: 添加仓位信息的股票列表
        """
        try:
            position_config = self.agent_config.get('strategy', {}).get('position', {})
            max_single = position_config.get('max_single', 0.1)
            max_total = position_config.get('max_total', 3)
            account_value = 100000  # 假设账户价值10万元

            # 限制持仓数量
            limited_stocks = stocks[:max_total]

            for stock in limited_stocks:
                # 根据买点信号确定仓位
                buy_signal = stock.get('buy_signal', 'normal')

                if buy_signal == 'best':
                    risk_level = 'high'
                elif buy_signal == 'good':
                    risk_level = 'normal'
                else:
                    risk_level = 'low'

                position_size = data_utils.calculate_position_size(
                    account_value, risk_level, max_single
                )

                stock['position_size'] = position_size
                stock['position_pct'] = round(position_size / account_value, 3)
                stock['risk_level'] = risk_level

            return limited_stocks

        except Exception as e:
            self.logger.error(f"Error calculating position sizes: {e}")
            return stocks[:3]  # 错误时最多返回3只

    def _filter_by_blacklist(self, stocks: List[Dict[str, Any]],
                            trade_date: str) -> List[Dict[str, Any]]:
        """
        步骤10: 黑名单筛选

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            List[Dict]: 筛选后的股票列表
        """
        try:
            filtered_stocks = []
            blacklist = db_manager.get_blacklist()
            blacklist_codes = {b.get('stock_code') for b in blacklist}

            # 获取涨跌停限制
            max_gain = self.limit_rules.get('max_gain', 9.9)
            max_loss = self.limit_rules.get('max_loss', -9.9)

            for stock in stocks:
                stock_code = stock.get('stock_code')
                stock_name = stock.get('stock_name', '')
                price_change_pct = stock.get('price_change_pct', 0)

                # 1. ST股票检查
                is_st = any(st_keyword in stock_name for st_keyword in self.st_rules)

                # 2. 黑名单检查
                in_blacklist = stock_code in blacklist_codes

                # 3. 涨跌停检查
                is_limit = (price_change_pct >= max_gain or price_change_pct <= max_loss)

                # 4. 新股检查（这里简化处理）
                is_new_stock = False  # 实际需要查询上市时间

                # 一票否决
                if not (is_st or in_blacklist or is_limit or is_new_stock):
                    filtered_stocks.append(stock)
                else:
                    reasons = []
                    if is_st:
                        reasons.append('ST股票')
                    if in_blacklist:
                        reasons.append('黑名单')
                    if is_limit:
                        reasons.append('涨跌停')
                    if is_new_stock:
                        reasons.append('新股')

                    self.logger.info(f"Stock {stock_code} filtered by blacklist: {', '.join(reasons)}")

            self.logger.info(f"Blacklist filter: {len(stocks)} -> {len(filtered_stocks)}")
            return filtered_stocks

        except Exception as e:
            self.logger.error(f"Error in blacklist filter: {e}")
            return stocks

    def get_selected_stocks(self) -> List[Dict[str, Any]]:
        """
        获取选股结果

        Returns:
            List[Dict]: 选股结果
        """
        return self.selected_stocks

    def get_filter_details(self) -> Dict[str, Any]:
        """
        获取筛选详情

        Returns:
            Dict: 筛选详情
        """
        return self.filter_details
