"""
集成测试配置文件
提供测试环境和fixtures
"""

import pytest
import sys
import os
import tempfile
import shutil
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line(
        "markers", "integration: 标记集成测试"
    )

@pytest.fixture(scope="session")
def project_root_dir():
    """项目根目录"""
    return project_root

@pytest.fixture(scope="function")
def temp_workspace():
    """创建临时工作空间"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    # 清理临时目录
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)

@pytest.fixture(scope="function")
def mock_config():
    """模拟配置"""
    return {
        'strategy': {
            'price_change_range': [3.0, 5.0],
            'volume_ratio_range': [1.5, 3.0],
            'turnover_rate_ranges': {
                'small': {'min': 5.0, 'max': 12.0},
                'medium': {'min': 3.0, 'max': 8.0}
            },
            'market_cap_range': [50.0, 200.0],
            'max_positions': 3,
            'max_single_position': 0.1,
            'stop_loss': -0.05,
            'take_profit': 0.08
        },
        'market_environment': {
            'bull_threshold': 0.03,
            'bear_threshold': -0.02,
            'adaptive_ranges': {
                'bull': {'min': 2.0, 'max': 6.0},
                'bear': {'min': 2.0, 'max': 4.0},
                'neutral': {'min': 3.0, 'max': 5.0}
            }
        },
        'wechat': {
            'push_deadline': '14:45:00',
            'retry_times': 2,
            'retry_interval': 1,
            'template_id': 'test_template'
        },
        'schedule': {
            'pre_start_time': '14:29:00',
            'data_collection_time': '14:30:00',
            'push_deadline': '14:45:00',
            'report_time': '15:10:00'
        },
        'data': {
            'retention_days': 30,
            'backup_enabled': True
        }
    }