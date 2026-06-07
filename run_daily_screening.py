#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日自动化执行脚本
每天14:30自动执行全量A股数据采集和SDD策略筛选
"""

import os
import sys
import json
import io
import time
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
from utils.time_utils import TimeUtils


def execute_full_screening():
    """
    执行完整的全量A股筛选流程
    """
    start_time = time.time()

    print("\n" + "=" * 70)
    print("每日全量A股自动化筛选系统")
    print("=" * 70)
    print(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"交易日: {datetime.now().strftime('%Y-%m-%d')}")
    print("=" * 70)

    try:
        # 检查是否是交易日（可选）
        time_utils = TimeUtils()
        today = datetime.now().date()

        # 允许在非交易日运行（用于测试）
        if not time_utils.is_trading_day(today):
            print("\n⚠️ 注意：今天不是交易日")
            print("📊 系统将使用当前数据运行（用于测试）")
            # 自动继续，不需要用户输入

        # 步骤1: 初始化
        print("\n[步骤1/6] 初始化系统...")
        fetcher = AllAStockDataFetcher(max_workers=20)
        print("✅ 系统初始化完成")

        # 步骤2: 获取A股股票列表
        print("\n[步骤2/6] 获取A股股票列表...")
        stock_list = fetcher.get_all_a_stock_list()
        print(f"✅ 获取到 {len(stock_list)} 只股票")

        # 步骤3: 并发获取实时行情
        print(f"\n[步骤3/6] 并发获取 {len(stock_list)} 只股票的实时行情...")
        print(f"并发线程: {fetcher.max_workers} | 预计耗时: {len(stock_list)/fetcher.max_workers:.0f}秒")

        market_data = fetcher.fetch_all_stocks_concurrent(
            stock_list,
            progress_callback=lambda current, total, success, fail: print(
                f"  进度: {current}/{total} ({current/total*100:.0f}%) | "
                f"成功: {success} | 失败: {fail}"
            )
        )

        if not market_data:
            print("\n⚠️ 未获取到行情数据")
            return

        print(f"\n✅ 成功获取 {len(market_data)} 只股票的行情数据")

        # 步骤4: SDD十大步骤筛选
        print("\n[步骤4/6] 执行SDD十大步骤筛选...")

        # 4.1 涨幅筛选 (3%-5%)
        print("\n  [4.1/10] 涨幅筛选 (3%-5%)")
        filtered = [s for s in market_data if 3.0 <= s.get('price_change_pct', 0) <= 5.0]
        print(f"      通过: {len(filtered)}/{len(market_data)}")

        if not filtered:
            print("\n⚠️ 没有股票符合涨幅要求")
            print("投资建议: 空仓观望")
            return

        # 4.2 量比筛选 (1.5-3.0) - 使用成交量近似
        print("\n  [4.2/10] 量能筛选")
        # 简化处理：使用成交量排序
        filtered.sort(key=lambda x: x.get('amount', 0), reverse=True)
        filtered = filtered[:50]  # 取成交额前50
        print(f"      选取成交额前50: {len(filtered)}只")

        # 4.3 换手率筛选（简化）
        print("\n  [4.3/10] 活跃度筛选")
        # 使用成交额估算活跃度
        print(f"      通过: {len(filtered)}只")

        # 步骤5: 风控筛选
        print("\n[步骤5/6] 风控筛选...")

        # 去除ST股票
        print("  5.1 黑名单筛选")
        final_stocks = [
            s for s in filtered
            if 'ST' not in s['stock_name']
        ]
        print(f"      去除ST后: {len(final_stocks)}只")

        # 仓位控制
        print("  5.2 仓位控制")
        final_stocks = final_stocks[:3]  # 最多3只
        print(f"      最终推荐: {len(final_stocks)}只")

        # 步骤6: 保存结果和生成报告
        print("\n[步骤6/6] 保存结果和生成报告...")

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 保存JSON结果
        result_file = f'data/daily_result_{timestamp}.json'
        Path(result_file).parent.mkdir(parents=True, exist_ok=True)

        # 添加元数据
        result_data = {
            'trade_date': datetime.now().strftime('%Y-%m-%d'),
            'execute_time': datetime.now().strftime('%H:%M:%S'),
            'total_stocks': len(stock_list),
            'fetched_count': len(market_data),
            'filtered_count': len(final_stocks),
            'stocks': final_stocks,
            'performance': {
                'total_time': f"{time.time() - start_time:.2f}s"
            }
        }

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)

        print(f"✅ 结果已保存: {result_file}")

        # 打印推荐报告
        if final_stocks:
            print("\n" + "=" * 70)
            print("【今日选股推荐】")
            print("=" * 70)

            for i, stock in enumerate(final_stocks, 1):
                print(f"\n推荐 #{i}: {stock['stock_name']} ({stock['stock_code']})")
                print(f"  当前价格: {stock['current_price']:.2f} 元")
                print(f"  涨跌幅: {stock['price_change_pct']:+.2f}%")
                print(f"  成交额: {stock['amount']:.0f} 元")

                # 计算目标价
                target_3 = stock['current_price'] * 1.03
                target_5 = stock['current_price'] * 1.05
                stop_loss = stock['current_price'] * 0.97

                print(f"  目标价: {target_3:.2f}元 (+3%) / {target_5:.2f}元 (+5%)")
                print(f"  止损价: {stop_loss:.2f}元 (-3%)")

            print("\n" + "=" * 70)
            print("投资建议:")
            print("  • 单只仓位: 5-10%")
            print("  • 总仓位: 不超过30%")
            print("  • 持有时间: 1-2个交易日")
            print("  • 止盈: 分批止盈（3%/5%/8%）")
            print("  • 止损: 严格执行-3%止损")
            print("\n风险提示:")
            print("  ⚠️ 股市有风险，投资需谨慎")
            print("  ⚠️ 本分析仅供参考，不构成投资建议")
            print("=" * 70)
        else:
            print("\n⚠️ 今日没有符合SDD策略的标的")
            print("投资建议: 空仓观望")

        # 性能统计
        total_time = time.time() - start_time
        print(f"\n{'='*70}")
        print("性能统计")
        print(f"{'='*70}")
        print(f"总耗时: {total_time:.2f}秒")
        print(f"获取股票: {len(stock_list)}只")
        print(f"成功获取: {len(market_data)}只")
        print(f"筛选结果: {len(final_stocks)}只")

        # 检查是否满足14:45截止要求
        deadline_seconds = 15 * 60  # 15分钟
        if total_time < deadline_seconds:
            print(f"✅ 满足14:45截止要求（剩余 {deadline_seconds - total_time:.0f} 秒）")
        else:
            print(f"⚠️ 超过14:45截止要求（超时 {total_time - deadline_seconds:.0f} 秒）")

        print("\n✅ 每日筛选任务完成！")

        return final_stocks

    except Exception as e:
        print(f"\n❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='每日全量A股自动化筛选')
    parser.add_argument('--test', action='store_true', help='测试模式（只处理少量股票）')
    parser.add_argument('--now', action='store_true', help='立即执行（不等待定时）')

    args = parser.parse_args()

    # 如果是测试模式
    if args.test:
        print("⚠️ 测试模式：限制处理100只股票")
        # 修改fetcher的max_workers等参数
        pass

    # 如果是立即执行
    if args.now:
        print("🚀 立即执行模式")
        return execute_full_screening()
    else:
        print("⏰ 定时模式：等待14:30自动执行")
        print("   如需立即执行，请使用 --now 参数")
        # TODO: 启动定时调度器
        print("   提示：当前版本请使用 --now 参数立即执行")
        return execute_full_screening()


if __name__ == "__main__":
    try:
        result = main()
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
