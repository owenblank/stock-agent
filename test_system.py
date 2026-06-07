"""
系统测试脚本
验证各个模块的基本功能
"""

import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试模块导入"""
    print("Testing imports...")
    try:
        from utils import db_manager, time_utils, data_utils
        from agents import (
            BaseAgent, CoordinatorAgent, DataCollectorAgent,
            StockSelectAgent, RiskControlAgent, WechatPushAgent, ReportAgent
        )
        print("[OK] All imports successful")
        return True
    except Exception as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_database():
    """测试数据库功能"""
    print("\nTesting database...")
    try:
        from utils import db_manager

        # 测试数据库连接
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            print(f"[OK] Database initialized with {len(tables)} tables")

        # 测试插入测试数据
        test_sector_data = [{
            'trade_date': '2024-01-01',
            'sector_name': 'TEST',
            'sector_code': 'TEST001',
            'avg_price_change': 2.5,
            'total_volume': 1000000,
            'total_amount': 50000000,
            'leading_stocks': '000001,000002',
            'rank': 1
        }]

        count = db_manager.insert_sector_data(test_sector_data)
        print(f"[OK] Inserted {count} test records")

        return True
    except Exception as e:
        print(f"[FAIL] Database test failed: {e}")
        return False

def test_time_utils():
    """测试时间工具"""
    print("\nTesting time utilities...")
    try:
        from utils import time_utils
        from datetime import datetime

        # 测试交易日判断
        is_trading = time_utils.is_trading_day()
        print(f"[OK] Today is trading day: {is_trading}")

        # 测试获取交易日期
        trade_date = time_utils.get_current_trade_date()
        print(f"[OK] Current trade date: {trade_date}")

        # 测试时间解析
        hours, minutes, seconds = time_utils.parse_time_str("14:30:00")
        print(f"[OK] Time parsing: {hours}:{minutes}:{seconds}")

        return True
    except Exception as e:
        print(f"[FAIL] Time utilities test failed: {e}")
        return False

def test_data_utils():
    """测试数据工具"""
    print("\nTesting data utilities...")
    try:
        from utils import data_utils

        # 测试模拟数据
        test_data = [
            {'stock_code': '000001', 'stock_name': 'Test Stock 1', 'current_price': 10.5, 'price_change_pct': 3.5, 'volume_ratio': 2.0, 'turnover_rate': 8.5, 'circulating_cap': 100.0},
            {'stock_code': '000002', 'stock_name': 'Test Stock 2', 'current_price': 15.2, 'price_change_pct': -1.2, 'volume_ratio': 0.8, 'turnover_rate': 5.2, 'circulating_cap': 150.0}
        ]

        # 测试数据清洗
        cleaned_data = data_utils.clean_market_data(test_data)
        print(f"[OK] Cleaned {len(cleaned_data)} stock records")

        # 测试Parquet保存
        success = data_utils.save_to_parquet(test_data, 'test_data.parquet')
        print(f"[OK] Parquet save: {success}")

        # 测试市场环境识别
        market_env = data_utils.identify_market_environment(test_data)
        print(f"[OK] Market environment: {market_env}")

        return True
    except Exception as e:
        print(f"[FAIL] Data utilities test failed: {e}")
        return False

def test_config_loading():
    """测试配置加载"""
    print("\nTesting configuration loading...")
    try:
        import yaml
        from pathlib import Path

        config_path = project_root / 'config.yaml'
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            print(f"[OK] Configuration loaded successfully")
            print(f"  - Strategy config: {'strategy' in config}")
            print(f"  - System config: {'system' in config}")
            print(f"  - Wechat config: {'wechat' in config}")
            return True
        else:
            print(f"[FAIL] Config file not found: {config_path}")
            return False
    except Exception as e:
        print(f"[FAIL] Configuration loading failed: {e}")
        return False

def test_agent_creation():
    """测试智能体创建"""
    print("\nTesting agent creation...")
    try:
        from agents import (
            CoordinatorAgent, DataCollectorAgent,
            StockSelectAgent, RiskControlAgent, WechatPushAgent, ReportAgent
        )

        # 加载配置
        import yaml
        with open(project_root / 'config.yaml', 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 创建智能体实例
        coordinator = CoordinatorAgent(name="test_coordinator", agent_config=config)
        print("[OK] Coordinator agent created")

        data_collector = DataCollectorAgent(name="test_data_collector", agent_config=config)
        print("[OK] Data collector agent created")

        stock_selector = StockSelectAgent(name="test_stock_selector", agent_config=config)
        print("[OK] Stock selector agent created")

        risk_controller = RiskControlAgent(name="test_risk_controller", agent_config=config)
        print("[OK] Risk controller agent created")

        wechat_pusher = WechatPushAgent(name="test_wechat_pusher", agent_config=config)
        print("[OK] Wechat pusher agent created")

        reporter = ReportAgent(name="test_reporter", agent_config=config)
        print("[OK] Reporter agent created")

        return True
    except Exception as e:
        print(f"[FAIL] Agent creation failed: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("尾盘3%-5%量化选股智能体系统 - 功能测试")
    print("=" * 60)

    tests = [
        ("模块导入", test_imports),
        ("配置加载", test_config_loading),
        ("数据库功能", test_database),
        ("时间工具", test_time_utils),
        ("数据工具", test_data_utils),
        ("智能体创建", test_agent_creation)
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"[FAIL] {test_name} test crashed: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Test results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("[SUCCESS] All tests passed! System is ready.")
        return 0
    else:
        print("[WARNING] Some tests failed, please check related modules.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
