"""
测试运行脚本
"""

import sys
import subprocess
from pathlib import Path


def run_unit_tests():
    """运行单元测试"""
    print("运行单元测试...")
    result = subprocess.run(
        ["pytest", "tests/unit/", "-v", "-m", "unit"],
        cwd=Path(__file__).parent.parent
    )
    return result.returncode == 0


def run_integration_tests():
    """运行集成测试"""
    print("运行集成测试...")
    result = subprocess.run(
        ["pytest", "tests/integration/", "-v", "-m", "integration"],
        cwd=Path(__file__).parent.parent
    )
    return result.returncode == 0


def run_all_tests():
    """运行所有测试"""
    print("运行所有测试...")
    result = subprocess.run(
        ["pytest", "tests/", "-v"],
        cwd=Path(__file__).parent.parent
    )
    return result.returncode == 0


def run_coverage_report():
    """运行测试覆盖率报告"""
    print("生成测试覆盖率报告...")
    result = subprocess.run(
        ["pytest", "tests/", "--cov=agents", "--cov=utils", "--cov-report=html"],
        cwd=Path(__file__).parent.parent
    )
    return result.returncode == 0


def main():
    """主函数"""
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == 'unit':
            success = run_unit_tests()
        elif command == 'integration':
            success = run_integration_tests()
        elif command == 'all':
            success = run_all_tests()
        elif command == 'coverage':
            success = run_coverage_report()
        else:
            print(f"未知命令: {command}")
            print("可用命令: unit, integration, all, coverage")
            return 1
    else:
        # 默认运行所有测试
        success = run_all_tests()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
