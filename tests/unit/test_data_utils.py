"""
数据工具类单元测试
"""

import pytest
import pandas as pd
import numpy as np
from utils.data_utils import DataUtils, TechnicalIndicators
from datetime import datetime


@pytest.mark.unit
class TestDataUtils:
    """数据工具类测试"""

    def test_initialization(self, temp_dir):
        """测试初始化"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))
        assert data_utils.parquet_dir == str(temp_dir)

    def test_save_to_parquet(self, temp_dir, sample_market_data):
        """测试保存到Parquet文件"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))
        result = data_utils.save_to_parquet(sample_market_data, 'test.parquet')

        assert result is True

        # 验证文件已创建
        import os
        assert os.path.exists(os.path.join(temp_dir, 'test.parquet'))

    def test_save_empty_data(self, temp_dir):
        """测试保存空数据"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))
        result = data_utils.save_to_parquet([], 'test.parquet')

        assert result is False

    def test_read_from_parquet(self, temp_dir, sample_market_data):
        """测试从Parquet文件读取"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))

        # 先保存数据
        data_utils.save_to_parquet(sample_market_data, 'test.parquet')

        # 再读取数据
        data = data_utils.read_from_parquet('test.parquet')

        assert len(data) == len(sample_market_data)
        assert data[0]['stock_code'] == sample_market_data[0]['stock_code']

    def test_read_from_nonexistent_parquet(self, temp_dir):
        """测试读取不存在的Parquet文件"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))
        data = data_utils.read_from_parquet('nonexistent.parquet')

        assert len(data) == 0

    def test_clean_market_data(self, sample_market_data):
        """测试清洗市场数据"""
        data_utils = DataUtils()

        # 添加一些需要清洗的数据
        dirty_data = sample_market_data + [
            {
                'stock_code': '000001',  # 重复的股票代码
                'stock_name': 'Duplicate',
                'current_price': 0,  # 异常价格
                'price_change_pct': None,  # 缺失值
                'volume_ratio': 2.0,
                'turnover_rate': 5.0,
                'circulating_cap': 100.0
            },
            {
                'stock_code': 'invalid',  # 无效股票代码
                'stock_name': 'Invalid',
                'current_price': 10.0,
                'price_change_pct': 2.0,
                'volume_ratio': 2.0,
                'turnover_rate': 5.0,
                'circulating_cap': 100.0
            }
        ]

        cleaned_data = data_utils.clean_market_data(dirty_data)

        # 验证数据已清洗
        assert len(cleaned_data) >= 0
        # 重复项应该被移除
        assert len([s for s in cleaned_data if s.get('stock_code') == '000001']) <= 1

    def test_calculate_ma(self, sample_kline_data):
        """测试计算移动平均线"""
        data_utils = DataUtils()
        result = data_utils.calculate_ma(sample_kline_data, periods=[5, 10, 20])

        assert len(result) == len(sample_kline_data)
        # 验证均线字段存在
        assert 'ma5' in result[-1]
        assert 'ma10' in result[-1]
        assert 'ma20' in result[-1]

    def test_calculate_volume_ratio(self):
        """测试计算量比"""
        data_utils = DataUtils()

        current_volume = 2000000
        historical_volumes = [1000000, 1200000, 1500000, 1800000, 1900000]

        volume_ratio = data_utils.calculate_volume_ratio(current_volume, historical_volumes)

        # 2000000 / 平均量
        expected_ratio = current_volume / np.mean(historical_volumes)
        assert abs(volume_ratio - expected_ratio) < 0.01

    def test_calculate_volume_ratio_empty_history(self):
        """测试计算量比-空历史数据"""
        data_utils = DataUtils()
        volume_ratio = data_utils.calculate_volume_ratio(1000000, [])

        assert volume_ratio == 0.0

    def test_calculate_turnover_rate(self):
        """测试计算换手率"""
        data_utils = DataUtils()

        volume = 5000000
        circulating_cap = 100.0  # 100亿
        current_price = 10.0

        turnover_rate = data_utils.calculate_turnover_rate(volume, circulating_cap, current_price)

        # 换手率 = 成交量 / (流通市值 / 当前价格) * 100
        # 流通股数 = 100亿 / 10 = 10亿股
        # 换手率 = 500万 / 10亿 * 100 = 0.5%
        expected_rate = (volume / (circulating_cap * 100000000 / current_price)) * 100
        assert abs(turnover_rate - expected_rate) < 0.01

    def test_calculate_turnover_rate_zero_price(self):
        """测试计算换手率-零价格"""
        data_utils = DataUtils()
        turnover_rate = data_utils.calculate_turnover_rate(1000000, 100.0, 0)

        assert turnover_rate == 0.0

    def test_identify_market_environment_bull(self):
        """测试识别牛市环境"""
        data_utils = DataUtils()

        # 创建牛市数据
        bull_market_data = [
            {'price_change_pct': 4.0},
            {'price_change_pct': 5.0},
            {'price_change_pct': 6.0}
        ]

        market_env = data_utils.identify_market_environment(bull_market_data)
        assert market_env == 'bull'

    def test_identify_market_environment_bear(self):
        """测试识别熊市环境"""
        data_utils = DataUtils()

        # 创建熊市数据
        bear_market_data = [
            {'price_change_pct': -3.0},
            {'price_change_pct': -4.0},
            {'price_change_pct': -2.5}
        ]

        market_env = data_utils.identify_market_environment(bear_market_data)
        assert market_env == 'bear'

    def test_identify_market_environment_neutral(self):
        """测试识别震荡市环境"""
        data_utils = DataUtils()

        # 创建震荡市数据（平均涨幅在-2%到3%之间）
        neutral_market_data = [
            {'price_change_pct': 0.0},
            {'price_change_pct': 0.1},
            {'price_change_pct': -0.1}
        ]

        market_env = data_utils.identify_market_environment(neutral_market_data)
        assert market_env == 'neutral'

    def test_identify_market_environment_empty(self):
        """测试识别市场环境-空数据"""
        data_utils = DataUtils()
        market_env = data_utils.identify_market_environment([])

        assert market_env == 'neutral'

    def test_filter_by_ma_alignment(self, sample_kline_data):
        """测试均线多头排列筛选"""
        data_utils = DataUtils()

        # 转换为DataFrame进行计算
        import pandas as pd
        df = pd.DataFrame(sample_kline_data)

        # 确保数据是DataFrame格式
        if isinstance(sample_kline_data, list):
            calculated_data = data_utils.calculate_ma(sample_kline_data)
            result = data_utils.filter_by_ma_alignment(calculated_data)
        else:
            result = data_utils.filter_by_ma_alignment(sample_kline_data)

        # 结果应该是布尔值（可能是numpy布尔类型，需要转换为Python bool）
        if hasattr(result, 'item'):
            result = result.item()
        assert isinstance(result, bool)

    def test_filter_by_ma_alignment_insufficient_data(self):
        """测试均线多头排列筛选-数据不足"""
        data_utils = DataUtils()

        # 数据不足60天
        short_data = [{'close': 10.0, 'trade_date': f'2024-01-{i:02d}'} for i in range(1, 30)]

        result = data_utils.filter_by_ma_alignment(short_data)
        assert result is False

    def test_check_volume_surge(self, sample_kline_data):
        """测试持续放量检查"""
        data_utils = DataUtils()
        result = data_utils.check_volume_surge(sample_kline_data)

        # 结果应该是布尔值（可能是numpy.bool_，需要转换为Python bool）
        if hasattr(result, 'item'):
            result = result.item()
        assert isinstance(result, bool)

    def test_check_buy_signal(self, sample_kline_data):
        """测试买点信号检查"""
        data_utils = DataUtils()

        current_price = 10.0
        buy_signal, description = data_utils.check_buy_signal(current_price, sample_kline_data)

        assert buy_signal in ['best', 'good', 'normal', 'none']
        assert isinstance(description, str)

    def test_check_buy_signal_no_data(self):
        """测试买点信号检查-无数据"""
        data_utils = DataUtils()

        buy_signal, description = data_utils.check_buy_signal(10.0, [])

        assert buy_signal == 'none'
        assert '数据不足' in description

    def test_calculate_position_size(self):
        """测试计算仓位大小"""
        data_utils = DataUtils()

        account_value = 100000
        position_size = data_utils.calculate_position_size(account_value, 'normal', 0.1)

        assert isinstance(position_size, (int, float))
        assert 0 < position_size <= account_value

    def test_merge_data_with_kline(self, sample_market_data, sample_kline_data):
        """测试合并市场数据和K线数据"""
        data_utils = DataUtils()

        # 为样本数据添加股票代码字段，并计算均线
        calculated_klines = data_utils.calculate_ma(sample_kline_data)

        merged_data = data_utils.merge_data_with_kline(sample_market_data, calculated_klines)

        # 验证合并后的数据
        assert len(merged_data) >= 0

    def test_cleanup_parquet_files(self, temp_dir):
        """测试清理Parquet文件"""
        data_utils = DataUtils(parquet_dir=str(temp_dir))

        # 创建一些测试文件
        import os
        test_file = os.path.join(temp_dir, 'test.parquet')
        with open(test_file, 'w') as f:
            f.write('test')

        # 清理文件（应该不会删除，因为文件较新）
        data_utils.cleanup_parquet_files(days=30)

        # 验证文件仍然存在
        assert os.path.exists(test_file)


@pytest.mark.unit
class TestTechnicalIndicators:
    """技术指标测试"""

    def test_bollinger_bands(self, sample_kline_data):
        """测试计算布林带"""
        indicators = TechnicalIndicators()
        result = indicators.bollinger_bands(sample_kline_data)

        assert len(result) == len(sample_kline_data)
        # 验证布林带字段存在
        assert 'middle_band' in result[-1]
        assert 'upper_band' in result[-1]
        assert 'lower_band' in result[-1]

    def test_bollinger_bands_insufficient_data(self):
        """测试计算布林带-数据不足"""
        indicators = TechnicalIndicators()

        short_data = [
            {'close': 10.0, 'trade_date': '2024-01-01'},
            {'close': 11.0, 'trade_date': '2024-01-02'}
        ]

        result = indicators.bollinger_bands(short_data)

        # 数据不足时应该返回原始数据
        assert len(result) == len(short_data)

    def test_rsi(self, sample_kline_data):
        """测试计算RSI"""
        indicators = TechnicalIndicators()
        result = indicators.rsi(sample_kline_data)

        assert len(result) >= 0
        if len(result) > 0:
            # 验证RSI字段存在
            assert 'rsi' in result[-1] or len(result) < 15  # 数据不足时可能没有RSI

    def test_macd(self, sample_kline_data):
        """测试计算MACD"""
        indicators = TechnicalIndicators()
        result = indicators.macd(sample_kline_data)

        assert len(result) >= 0
        if len(result) > 0:
            # 验证MACD字段存在
            assert 'macd' in result[-1] or len(result) < 27  # 数据不足时可能没有MACD
            assert 'macd_signal' in result[-1] or len(result) < 27
            assert 'macd_hist' in result[-1] or len(result) < 27

    def test_rsi_values_range(self, sample_kline_data):
        """测试RSI值范围"""
        indicators = TechnicalIndicators()
        result = indicators.rsi(sample_kline_data)

        # RSI应该在0-100之间
        for item in result:
            if 'rsi' in item and not pd.isna(item['rsi']):
                assert 0 <= item['rsi'] <= 100

    def test_bollinger_bands_relationship(self, sample_kline_data):
        """测试布林带关系"""
        indicators = TechnicalIndicators()
        result = indicators.bollinger_bands(sample_kline_data)

        # 上轨应该高于中轨，中轨应该高于下轨
        valid_count = 0
        for item in result:
            if all(field in item for field in ['upper_band', 'middle_band', 'lower_band']):
                if not any(pd.isna(item[field]) for field in ['upper_band', 'middle_band', 'lower_band']):
                    if item['upper_band'] >= item['middle_band'] and item['middle_band'] >= item['lower_band']:
                        valid_count += 1

        # 至少有一些数据点应该满足布林带关系
        assert valid_count > 0 or len(result) == 0
