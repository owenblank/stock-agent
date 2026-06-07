"""
pytest配置和测试固件
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import yaml
import os


@pytest.fixture
def temp_dir():
    """创建临时目录"""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    # 清理临时目录
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def test_config():
    """测试配置"""
    return {
        'strategy': {
            'price_change': {
                'bull_market': [2.0, 6.0],
                'bear_market': [2.0, 4.0],
                'neutral_market': [3.0, 5.0]
            },
            'volume_ratio': {
                'min': 1.5,
                'max': 3.0,
                'exclude_threshold': 5.0
            },
            'turnover_rate': {
                'market_cap_50_100': [5.0, 12.0],
                'market_cap_100_200': [3.0, 8.0]
            },
            'circulating_cap': {
                'min': 50,
                'max': 200,
                'bull_max': 300,
                'bear_min': 80
            },
            'ma_periods': [5, 10, 20, 60],
            'position': {
                'max_single': 0.1,
                'max_total': 3,
                'max_daily_loss': 0.02,
                'max_hold_days': 2
            }
        },
        'market_environment': {
            'market_type_threshold': {
                'bull': 0.03,
                'bear': -0.02
            },
            'sector_heat': {
                'top_sector_count': 5,
                'min_sector_gain': 0.5
            }
        },
        'system': {
            'schedule': {
                'pre_start': "14:29:00",
                'data_collect': "14:30:00",
                'push_deadline': "14:45:00",
                'report_time': "15:10:00"
            },
            'data_retention': {
                'sqlite_days': 90,
                'parquet_days': 30
            }
        },
        'wechat': {
            'appid': 'test_appid',
            'appsecret': 'test_secret',
            'template_id': 'test_template',
            'push': {
                'deadline': "14:45:00",
                'retry_times': 2,
                'final_retry_time': "14:44:30",
                'max_stocks_per_message': 10
            }
        },
        'blacklist': {
            'st_rules': ['ST', '*ST', 'S*ST', 'SST'],
            'new_stock_days': 30,
            'limit_rules': {
                'max_gain': 9.9,
                'max_loss': -9.9
            },
            'announcement_keywords': [
                '减持', '质押', '诉讼', '立案', '调查', '处罚', '退市'
            ]
        },
        'risk_control': {
            'take_profit': {
                'first_level': 0.03,
                'second_level': 0.05,
                'third_level': 0.08
            },
            'stop_loss': {
                'normal': -0.03,
                'aggressive': -0.02
            }
        }
    }


@pytest.fixture
def sample_market_data():
    """样本市场数据"""
    return [
        {
            'trade_date': '2024-01-15',
            'stock_code': '000001',
            'stock_name': 'TestStock1',
            'current_price': 10.50,
            'price_change': 0.35,
            'price_change_pct': 3.5,
            'volume_ratio': 2.0,
            'turnover_rate': 8.5,
            'circulating_cap': 100.0,
            'volume': 1000000,
            'amount': 10500000
        },
        {
            'trade_date': '2024-01-15',
            'stock_code': '000002',
            'stock_name': 'TestStock2',
            'current_price': 15.20,
            'price_change': -0.18,
            'price_change_pct': -1.2,
            'volume_ratio': 0.8,
            'turnover_rate': 5.2,
            'circulating_cap': 150.0,
            'volume': 800000,
            'amount': 12160000
        },
        {
            'trade_date': '2024-01-15',
            'stock_code': '000003',
            'stock_name': 'TestStock3',
            'current_price': 20.30,
            'price_change': 0.81,
            'price_change_pct': 4.0,
            'volume_ratio': 2.5,
            'turnover_rate': 9.8,
            'circulating_cap': 80.0,
            'volume': 1500000,
            'amount': 30450000
        }
    ]


@pytest.fixture
def sample_sector_data():
    """样本板块数据"""
    return [
        {
            'trade_date': '2024-01-15',
            'sector_name': 'Technology',
            'sector_code': 'BK001',
            'avg_price_change': 3.5,
            'total_volume': 50000000,
            'total_amount': 750000000,
            'leading_stocks': '000001,000003,000005',
            'rank': 1
        },
        {
            'trade_date': '2024-01-15',
            'sector_name': 'Healthcare',
            'sector_code': 'BK002',
            'avg_price_change': 2.8,
            'total_volume': 30000000,
            'total_amount': 450000000,
            'leading_stocks': '000002,000004,000006',
            'rank': 2
        }
    ]


@pytest.fixture
def sample_kline_data():
    """样本K线数据"""
    import pandas as pd
    from datetime import datetime, timedelta

    dates = [datetime.now() - timedelta(days=i) for i in range(100, 0, -1)]
    kline_data = []

    for i, date in enumerate(dates):
        price = 10 + i * 0.1
        kline_data.append({
            'stock_code': '000001',
            'trade_date': date.strftime('%Y-%m-%d'),
            'open': round(price, 2),
            'close': round(price + 0.2, 2),
            'high': round(price + 0.5, 2),
            'low': round(price - 0.3, 2),
            'volume': 1000000 + i * 10000,
            'amount': round((1000000 + i * 10000) * (price + 0.2), 2)
        })

    return kline_data


@pytest.fixture
def mock_db(temp_dir):
    """模拟数据库"""
    from utils.db_utils import DatabaseManager

    db_path = temp_dir / "test.db"
    db = DatabaseManager(str(db_path))
    return db


# 配置pytest
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line(
        "markers", "unit: Unit tests"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests"
    )
    config.addinivalue_line(
        "markers", "slow: Slow running tests"
    )
