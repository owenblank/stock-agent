#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
真实行情数据获取 - 使用腾讯财经API
"""

import requests
import json
import time
import sys
import io
from datetime import datetime

# 设置标准输出为UTF-8编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def get_tencent_realtime_data():
    """使用腾讯财经API获取真实行情数据"""

    # 精选A股股票池
    stock_list = [
        'sh600519',  # 贵州茅台
        'sz000858',  # 五粮液
        'sh600036',  # 招商银行
        'sz000001',  # 平安银行
        'sh601318',  # 中国平安
        'sz000002',  # 万科A
        'sz000333',  # 美的集团
        'sz000651',  # 格力电器
        'sz002415',  # 海康威视
        'sz002594',  # 比亚迪
    ]

    print(f"{'='*70}")
    print("使用腾讯财经API获取真实行情数据")
    print(f"{'='*70}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    market_data = []
    success_count = 0

    for i, stock_code in enumerate(stock_list[:5], 1):  # 先测试5只
        print(f"\n[{i}/5] 获取 {stock_code}...")

        try:
            # 腾讯财经API
            url = f"http://qt.gtimg.cn/q={stock_code}"
            response = requests.get(url, timeout=10)
            response.encoding = 'gbk'

            if response.status_code == 200 and response.text:
                # 解析数据
                data = response.text.strip()
                if '~' in data:
                    fields = data.split('~')

                    if len(fields) > 30:
                        stock_name = fields[1]
                        current_price = float(fields[3]) if fields[3] else 0
                        pre_close = float(fields[4]) if fields[4] else 0

                        if current_price > 0 and pre_close > 0:
                            price_change = current_price - pre_close
                            price_change_pct = (price_change / pre_close) * 100

                            stock_info = {
                                'stock_code': stock_code[2:],  # 去掉sh/sz前缀
                                'stock_name': stock_name,
                                'current_price': current_price,
                                'pre_close': pre_close,
                                'price_change': price_change,
                                'price_change_pct': price_change_pct,
                                'data_source': 'TENCENT_API',
                                'fetch_time': datetime.now().strftime('%H:%M:%S')
                            }

                            market_data.append(stock_info)
                            success_count += 1

                            print(f"  ✓ {stock_name}: {current_price:.2f}元 ({price_change_pct:+.2f}%)")
                        else:
                            print(f"  ✗ 价格数据无效")
                    else:
                        print(f"  ✗ 数据格式错误")
                else:
                    print(f"  ✗ 数据分隔符未找到")
            else:
                print(f"  ✗ HTTP状态码: {response.status_code}")

        except Exception as e:
            print(f"  ✗ 获取失败: {e}")

        time.sleep(0.5)  # 避免请求过快

    print(f"\n{'='*70}")
    print(f"获取完成: 成功{success_count}只")
    print(f"{'='*70}")

    return market_data


def analyze_real_stocks(market_data):
    """分析真实股票数据"""

    if not market_data:
        print("没有可分析的股票数据")
        return

    print(f"\n{'='*70}")
    print("股票分析结果")
    print(f"{'='*70}")

    for stock in market_data:
        print(f"\n【{stock['stock_name']} ({stock['stock_code']})】")
        print(f"  当前价格: {stock['current_price']:.2f} 元")
        print(f"  涨跌幅: {stock['price_change_pct']:+.2f}%")

        # 判断是否符合SDD策略
        if 3.0 <= stock['price_change_pct'] <= 5.0:
            print(f"  ✅ 符合涨幅要求 (3%-5%)")
            recommendation = "可考虑"
        elif stock['price_change_pct'] > 5.0:
            print(f"  ⚠️ 涨幅过大 (>5%)")
            recommendation = "观望"
        elif stock['price_change_pct'] < 3.0:
            print(f"  ⚠️ 涨幅不足 (<3%)")
            recommendation = "不推荐"
        else:
            recommendation = "观望"

        print(f"  建议: {recommendation}")

        # 计算目标价
        target_3 = stock['current_price'] * 1.03
        target_5 = stock['current_price'] * 1.05
        stop_loss = stock['current_price'] * 0.97

        print(f"  目标价: {target_3:.2f}元 (+3%) / {target_5:.2f}元 (+5%)")
        print(f"  止损价: {stop_loss:.2f}元 (-3%)")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("真实行情数据测试")
    print("=" * 70)

    # 获取真实数据
    market_data = get_tencent_realtime_data()

    # 分析数据
    if market_data:
        analyze_real_stocks(market_data)

        # 保存结果
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = f'data/real_tencent_data_{timestamp}.json'

        import os
        os.makedirs('data', exist_ok=True)

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(market_data, f, ensure_ascii=False, indent=2)

        print(f"\n✅ 数据已保存: {result_file}")
    else:
        print("\n❌ 未能获取到真实数据")
        print("可能原因:")
        print("  1. 网络连接问题")
        print("  2. API访问限制")
        print("  3. 非交易时间（数据可能不是最新的）")
        print("\n建议:")
        print("  • 检查网络连接")
        print("  • 在交易时间（周一至周五 9:30-15:00）运行")
        print("  • 或使用历史数据分析")
