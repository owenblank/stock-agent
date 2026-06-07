#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
快速测试脚本：全量A股数据获取和筛选
"""

import sys
import io
from datetime import datetime
from pathlib import Path

# 设置UTF-8编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.all_a_stock_fetcher import AllAStockDataFetcher


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("全量A股数据获取和筛选测试")
    print("=" * 70)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 创建获取器
    print("\n初始化数据获取器...")
    fetcher = AllAStockDataFetcher(max_workers=20)
    print("✅ 获取器初始化完成")

    # 获取股票列表
    print("\n[1/3] 获取A股股票列表...")
    stock_list = fetcher.get_all_a_stock_list()
    print(f"✅ 获取到 {len(stock_list)} 只股票")

    # 如果列表为空，使用内置列表
    if not stock_list:
        print("⚠️ 未获取到股票列表，使用内置列表")
        stock_list = fetcher._get_built_in_stock_list()
        print(f"✅ 使用内置列表，包含 {len(stock_list)} 只主要股票")

    # 限制测试数量（如果列表太大）
    if len(stock_list) > 100:
        print(f"⚠️ 股票列表过大({len(stock_list)}只)，限制测试100只")
        stock_list = stock_list[:100]

    # 并发获取行情数据
    print(f"\n[2/3] 并发获取 {len(stock_list)} 只股票的行情数据...")
    print(f"并发线程数: {fetcher.max_workers}")

    market_data = fetcher.fetch_all_stocks_concurrent(
        stock_list,
        progress_callback=lambda current, total, success, fail: print(
            f"  进度: {current}/{total} | 成功: {success} | 失败: {fail}"
        ) if current % 10 == 0 or current == total else None
    )

    if not market_data:
        print("\n❌ 未获取到行情数据")
        return 1

    print(f"\n✅ 成功获取 {len(market_data)} 只股票的行情数据")

    # SDD策略筛选
    print(f"\n[3/3] 执行SDD策略筛选...")

    # 涨幅筛选
    print("\n  步骤1: 涨幅筛选 (3%-5%)")
    step1_filtered = [
        s for s in market_data
        if 3.0 <= s.get('price_change_pct', 0) <= 5.0
    ]
    print(f"    通过: {len(step1_filtered)}/{len(market_data)}")

    if step1_filtered:
        print("\n" + "=" * 70)
        print("筛选结果（涨幅3%-5%）")
        print("=" * 70)

        for i, stock in enumerate(step1_filtered[:20], 1):
            print(
                f"{i}. {stock['stock_name']} ({stock['stock_code']}) - "
                f"{stock['current_price']:.2f}元 ({stock['price_change_pct']:+.2f}%)"
            )

        if len(step1_filtered) > 20:
            print(f"\n... 还有 {len(step1_filtered) - 20} 只股票")

        # 保存结果
        print("\n保存筛选结果...")
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = f'data/test_result_{timestamp}.json'

        Path(result_file).parent.mkdir(parents=True, exist_ok=True)

        import json
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(step1_filtered, f, ensure_ascii=False, indent=2)

        print(f"✅ 结果已保存: {result_file}")

        print("\n" + "=" * 70)
        print(f"测试完成！筛选出 {len(step1_filtered)} 只符合SDD策略的股票")
        print("=" * 70)

    else:
        print("\n⚠️ 当前没有股票符合SDD策略要求（涨幅3%-5%）")
        print("建议：")
        print("  • 在交易时间（9:30-15:00）运行")
        print("  • 特别是尾盘时段（14:30-14:50）")
        print("  • 当前时刻可能不是最佳采样时间")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
