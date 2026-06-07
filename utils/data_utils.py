"""
数据工具类
提供Parquet文件读写、数据清洗和技术指标计算功能
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class DataUtils:
    """数据工具类"""

    def __init__(self, parquet_dir: str = "data/parquet"):
        """
        初始化数据工具

        Args:
            parquet_dir: Parquet文件存储目录
        """
        self.parquet_dir = parquet_dir
        self._ensure_directory()

    def _ensure_directory(self):
        """确保存储目录存在"""
        if not os.path.exists(self.parquet_dir):
            os.makedirs(self.parquet_dir)
            logger.info(f"Created parquet directory: {self.parquet_dir}")

    def save_to_parquet(self, data: List[Dict[str, Any]], filename: str,
                       partition_cols: Optional[List[str]] = None) -> bool:
        """
        保存数据到Parquet文件

        Args:
            data: 数据列表
            filename: 文件名
            partition_cols: 分区列（可选）

        Returns:
            bool: 是否成功
        """
        try:
            if not data:
                logger.warning("No data to save")
                return False

            df = pd.DataFrame(data)
            filepath = os.path.join(self.parquet_dir, filename)

            # 如果指定了分区列，使用分区保存
            if partition_cols:
                df.to_parquet(
                    filepath,
                    engine='pyarrow',
                    compression='snappy',
                    partition_cols=partition_cols
                )
            else:
                df.to_parquet(
                    filepath,
                    engine='pyarrow',
                    compression='snappy'
                )

            logger.info(f"Saved {len(data)} records to {filepath}")
            return True

        except Exception as e:
            logger.error(f"Failed to save parquet file: {e}")
            return False

    def read_from_parquet(self, filename: str,
                         filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        从Parquet文件读取数据

        Args:
            filename: 文件名
            filters: 过滤条件（可选）

        Returns:
            List[Dict]: 数据列表
        """
        try:
            filepath = os.path.join(self.parquet_dir, filename)

            if not os.path.exists(filepath):
                logger.warning(f"Parquet file not found: {filepath}")
                return []

            # 读取数据
            if filters:
                df = pd.read_parquet(filepath, filters=filters)
            else:
                df = pd.read_parquet(filepath)

            data = df.to_dict('records')
            logger.info(f"Read {len(data)} records from {filepath}")
            return data

        except Exception as e:
            logger.error(f"Failed to read parquet file: {e}")
            return []

    def clean_market_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        清洗市场数据

        Args:
            data: 原始市场数据

        Returns:
            List[Dict]: 清洗后的数据
        """
        if not data:
            return []

        df = pd.DataFrame(data)

        # 删除重复数据
        df = df.drop_duplicates(subset=['stock_code'], keep='last')

        # 填充缺失值
        numeric_columns = ['current_price', 'price_change', 'price_change_pct',
                          'volume_ratio', 'turnover_rate', 'circulating_cap']

        for col in numeric_columns:
            if col in df.columns:
                df[col] = df[col].fillna(0)

        # 删除异常值
        df = df[(df['current_price'] > 0) &
                (df.get('circulating_cap', 0) > 0) &
                (df['volume_ratio'] >= 0)]

        # 格式化数值
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # 删除无效股票代码
        df = df[df['stock_code'].str.match(r'^\d{6}$')]

        data = df.to_dict('records')
        logger.info(f"Cleaned market data: {len(data)} records")
        return data

    def calculate_ma(self, data: List[Dict[str, Any]], periods: List[int] = [5, 10, 20, 60]) -> List[Dict[str, Any]]:
        """
        计算移动平均线

        Args:
            data: K线数据
            periods: 均线周期列表

        Returns:
            List[Dict]: 包含均线的数据
        """
        if not data:
            return []

        df = pd.DataFrame(data)
        df = df.sort_values('trade_date')

        # 计算各周期均线
        for period in periods:
            df[f'ma{period}'] = df['close'].rolling(window=period).mean()

        data = df.to_dict('records')
        return data

    def calculate_volume_ratio(self, current_volume: int,
                              historical_volumes: List[int]) -> float:
        """
        计算量比

        Args:
            current_volume: 当日成交量
            historical_volumes: 历史成交量列表（最近5日）

        Returns:
            float: 量比
        """
        if not historical_volumes or len(historical_volumes) < 5:
            return 0.0

        # 计算过去5日平均成交量
        avg_volume = np.mean(historical_volumes[-5:])

        if avg_volume == 0:
            return 0.0

        # 量比 = 当日成交量 / 过去5日平均成交量
        volume_ratio = current_volume / avg_volume
        return round(volume_ratio, 2)

    def calculate_turnover_rate(self, volume: int, circulating_cap: float,
                               current_price: float) -> float:
        """
        计算换手率

        Args:
            volume: 成交量
            circulating_cap: 流通市值（亿）
            current_price: 当前价格

        Returns:
            float: 换手率（%）
        """
        try:
            # 流通市值（元）= 流通市值（亿） * 100000000
            circulating_value = circulating_cap * 100000000

            # 流通股数 = 流通市值 / 当前价格
            if current_price == 0:
                return 0.0

            circulating_shares = circulating_value / current_price

            # 换手率 = 成交量 / 流通股数 * 100
            if circulating_shares == 0:
                return 0.0

            turnover_rate = (volume / circulating_shares) * 100
            return round(turnover_rate, 2)

        except Exception as e:
            logger.error(f"Error calculating turnover rate: {e}")
            return 0.0

    def identify_market_environment(self, market_data: List[Dict[str, Any]],
                                   threshold: Dict[str, float] = None) -> str:
        """
        识别市场环境

        Args:
            market_data: 市场数据
            threshold: 阈值配置

        Returns:
            str: 市场类型（bull/bear/neutral）
        """
        if not market_data:
            return 'neutral'

        if threshold is None:
            threshold = {
                'bull': 0.03,    # 大盘涨幅>3%为牛市
                'bear': -0.02    # 大盘涨幅<-2%为熊市
            }

        df = pd.DataFrame(market_data)

        # 计算平均涨幅
        avg_change_pct = df['price_change_pct'].mean()

        if avg_change_pct >= threshold['bull']:
            return 'bull'
        elif avg_change_pct <= threshold['bear']:
            return 'bear'
        else:
            return 'neutral'

    def filter_by_ma_alignment(self, kline_data: List[Dict[str, Any]],
                              ma_periods: List[int] = [5, 10, 20, 60]) -> bool:
        """
        判断K线均线是否多头排列

        Args:
            kline_data: K线数据
            ma_periods: 均线周期

        Returns:
            bool: 是否多头排列
        """
        if not kline_data or len(kline_data) < max(ma_periods):
            return False

        df = pd.DataFrame(kline_data)
        df = df.sort_values('trade_date')

        # 计算均线
        calculated_data = self.calculate_ma(kline_data, ma_periods)
        df = pd.DataFrame(calculated_data)
        df = df.sort_values('trade_date')
        latest = df.iloc[-1]

        # 检查均线多头排列：短期均线 > 中期均线 > 长期均线
        try:
            ma5 = latest[f'ma{ma_periods[0]}']
            ma10 = latest[f'ma{ma_periods[1]}']
            ma20 = latest[f'ma{ma_periods[2]}']
            ma60 = latest[f'ma{ma_periods[3]}']

            # 所有均线值必须有效且递增
            if pd.isna(ma5) or pd.isna(ma10) or pd.isna(ma20) or pd.isna(ma60):
                return False

            is_aligned = (ma5 > ma10) and (ma10 > ma20) and (ma20 > ma60)
            return is_aligned

        except Exception as e:
            logger.error(f"Error checking MA alignment: {e}")
            return False

    def check_volume_surge(self, kline_data: List[Dict[str, Any]],
                          surge_days: int = 3,
                          surge_ratio: float = 1.2) -> bool:
        """
        检查是否持续放量（台阶式放量）

        Args:
            kline_data: K线数据
            surge_days: 检查天数
            surge_ratio: 放量比例

        Returns:
            bool: 是否持续放量
        """
        if not kline_data or len(kline_data) < surge_days + 1:
            return False

        df = pd.DataFrame(kline_data)
        df = df.sort_values('trade_date')
        recent_data = df.tail(surge_days + 1)

        # 计算最近5日平均成交量
        avg_volume = recent_data['volume'].mean()

        # 检查当日成交量是否达到平均成交量的指定比例
        latest_volume = recent_data.iloc[-1]['volume']
        if avg_volume == 0:
            return False

        volume_ratio = latest_volume / avg_volume

        # 检查是否台阶式放量（每日递增）
        volumes = recent_data['volume'].tolist()
        is_stepwise = all(volumes[i] > volumes[i-1] for i in range(1, len(volumes)))

        return volume_ratio >= surge_ratio and is_stepwise

    def check_buy_signal(self, current_price: float,
                        kline_data: List[Dict[str, Any]]) -> Tuple[str, str]:
        """
        判断买点信号

        Args:
            current_price: 当前价格
            kline_data: K线数据

        Returns:
            Tuple[str, str]: (买点类型, 描述)
        """
        if not kline_data or len(kline_data) < 20:
            return 'none', '数据不足'

        df = pd.DataFrame(kline_data)
        df = df.sort_values('trade_date')
        latest = df.iloc[-1]

        # 最佳买点：回踩5日线不破
        if 'ma5' in df.columns:
            ma5 = latest['ma5']
            if not pd.isna(ma5) and abs(current_price - ma5) / ma5 < 0.02:
                return 'best', '回踩5日线不破'

        # 次佳买点：回踩10日线不破
        if 'ma10' in df.columns:
            ma10 = latest['ma10']
            if not pd.isna(ma10) and abs(current_price - ma10) / ma10 < 0.02:
                return 'good', '回踩10日线不破'

        return 'normal', '常规买点'

    def calculate_position_size(self, account_value: float,
                                risk_level: str = 'normal',
                                max_single: float = 0.1) -> float:
        """
        计算建议仓位大小

        Args:
            account_value: 账户总值
            risk_level: 风险等级
            max_single: 单只股票最大仓位

        Returns:
            float: 建议仓位大小
        """
        risk_multipliers = {
            'low': 0.5,
            'normal': 1.0,
            'high': 1.5
        }

        multiplier = risk_multipliers.get(risk_level, 1.0)
        position_size = min(max_single * multiplier, max_single)

        return round(account_value * position_size, 2)

    def merge_data_with_kline(self, market_data: List[Dict[str, Any]],
                              kline_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        合并市场数据和K线数据

        Args:
            market_data: 市场数据
            kline_data: K线数据

        Returns:
            List[Dict]: 合并后的数据
        """
        if not market_data:
            return []

        market_df = pd.DataFrame(market_data)

        if not kline_data:
            return market_data.to_dict('records')

        kline_df = pd.DataFrame(kline_data)

        # 按股票代码合并
        merged_df = market_df.merge(
            kline_df[['stock_code', 'ma5', 'ma10', 'ma20', 'ma60']],
            on='stock_code',
            how='left'
        )

        return merged_df.to_dict('records')

    def cleanup_parquet_files(self, days: int = 30):
        """
        清理旧的Parquet文件

        Args:
            days: 保留天数
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            for filename in os.listdir(self.parquet_dir):
                if filename.endswith('.parquet'):
                    filepath = os.path.join(self.parquet_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getmtime(filepath))

                    if file_time < cutoff_date:
                        os.remove(filepath)
                        logger.info(f"Deleted old parquet file: {filename}")

        except Exception as e:
            logger.error(f"Failed to cleanup parquet files: {e}")


class TechnicalIndicators:
    """技术指标计算类"""

    @staticmethod
    def bollinger_bands(data: List[Dict[str, Any]], period: int = 20,
                       std_dev: float = 2.0) -> List[Dict[str, Any]]:
        """
        计算布林带

        Args:
            data: K线数据
            period: 周期
            std_dev: 标准差倍数

        Returns:
            List[Dict]: 包含布林带的数据
        """
        if not data:
            return []

        df = pd.DataFrame(data)
        df = df.sort_values('trade_date')

        # 计算中轨（移动平均）
        df['middle_band'] = df['close'].rolling(window=period).mean()

        # 计算标准差
        rolling_std = df['close'].rolling(window=period).std()

        # 计算上轨和下轨
        df['upper_band'] = df['middle_band'] + (std_dev * rolling_std)
        df['lower_band'] = df['middle_band'] - (std_dev * rolling_std)

        return df.to_dict('records')

    @staticmethod
    def rsi(data: List[Dict[str, Any]], period: int = 14) -> List[Dict[str, Any]]:
        """
        计算相对强弱指标（RSI）

        Args:
            data: K线数据
            period: 周期

        Returns:
            List[Dict]: 包含RSI的数据
        """
        if not data or len(data) < period + 1:
            return []

        df = pd.DataFrame(data)
        df = df.sort_values('trade_date')

        # 计算价格变化
        delta = df['close'].diff()

        # 分离上涨和下跌
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)

        # 计算平均涨跌幅
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()

        # 计算RSI
        rs = avg_gain / avg_loss
        df['rsi'] = 100 - (100 / (1 + rs))

        return df.to_dict('records')

    @staticmethod
    def macd(data: List[Dict[str, Any]], fast: int = 12, slow: int = 26,
            signal: int = 9) -> List[Dict[str, Any]]:
        """
        计算MACD指标

        Args:
            data: K线数据
            fast: 快速EMA周期
            slow: 慢速EMA周期
            signal: 信号线周期

        Returns:
            List[Dict]: 包含MACD的数据
        """
        if not data or len(data) < slow + signal:
            return []

        df = pd.DataFrame(data)
        df = df.sort_values('trade_date')

        # 计算EMA
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()

        # 计算MACD线
        df['macd'] = ema_fast - ema_slow

        # 计算信号线
        df['macd_signal'] = df['macd'].ewm(span=signal, adjust=False).mean()

        # 计算柱状图
        df['macd_hist'] = df['macd'] - df['macd_signal']

        return df.to_dict('records')


# 全局数据工具实例
data_utils = DataUtils()
technical_indicators = TechnicalIndicators()
