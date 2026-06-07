"""
复盘智能体
负责每日统计和周报生成
"""

from agents.base_agent import BaseAgent
from utils.db_utils import db_manager
from utils.time_utils import TimeUtils
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class ReportAgent(BaseAgent):
    """复盘智能体"""

    def __init__(self, name: str = "reporter",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化复盘智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 获取策略配置
        position_config = self.agent_config.get('strategy', {}).get('position', {})
        self.max_daily_loss = position_config.get('max_daily_loss', 0.02)

        # 复盘结果
        self.daily_report = {}
        self.weekly_report = {}

        self.logger.info("Report agent initialized")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'REPORT_REQUEST':
            return self._handle_report_request(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_report_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理复盘请求

        Args:
            message: 复盘请求消息

        Returns:
            Dict: 复盘结果
        """
        try:
            trade_date = message.get('trade_date')
            if not trade_date:
                trade_date = TimeUtils.get_current_trade_date()

            self.logger.info(f"Starting report generation for {trade_date}")

            # 生成每日复盘报告
            daily_report = self._generate_daily_report(trade_date)
            self.daily_report = daily_report

            # 检查是否需要生成周报（每周一）
            current_date = datetime.strptime(trade_date, '%Y-%m-%d')
            if current_date.weekday() == 0:  # 周一
                weekly_report = self._generate_weekly_report(trade_date)
                self.weekly_report = weekly_report
            else:
                self.weekly_report = {}

            # 保存到数据库
            self._save_daily_report(daily_report, trade_date)

            self.logger.info("Report generation completed")

            return self._create_success_response(
                message="复盘报告生成完成",
                daily_report=daily_report,
                weekly_report=self.weekly_report if self.weekly_report else None,
                trade_date=trade_date
            )

        except Exception as e:
            self.logger.error(f"Error in report generation: {e}")
            return self._create_error_response(
                error_code="REPORT_GENERATION_ERROR",
                error_message=str(e)
            )

    def _generate_daily_report(self, trade_date: str) -> Dict[str, Any]:
        """
        生成每日复盘报告

        Args:
            trade_date: 交易日期

        Returns:
            Dict: 每日复盘报告
        """
        try:
            # 1. 选股结果统计
            stock_pool = db_manager.get_stock_pool(trade_date)
            stock_pool_count = len(stock_pool)

            # 2. 推送情况统计
            push_logs = db_manager.get_market_data(trade_date)
            push_count = len([log for log in push_logs if log])

            # 3. 模拟交易统计
            trade_records = self._get_trade_records(trade_date)
            trade_count = len(trade_records)

            # 4. 收益统计
            profit_loss = self._calculate_daily_profit_loss(trade_date)

            # 5. 胜率统计
            win_rate = self._calculate_win_rate(trade_date)

            # 6. 最大回撤
            max_drawdown = self._calculate_max_drawdown(trade_date)

            # 7. 市场环境
            market_env = self._identify_market_environment(trade_date)

            # 8. 生成报告内容
            report_content = self._format_daily_report(
                trade_date, market_env, stock_pool_count,
                push_count, trade_count, win_rate, profit_loss, max_drawdown
            )

            return {
                'trade_date': trade_date,
                'market_environment': market_env,
                'stock_pool_count': stock_pool_count,
                'push_count': push_count,
                'trade_count': trade_count,
                'win_rate': win_rate,
                'profit_loss': profit_loss,
                'max_drawdown': max_drawdown,
                'report_content': report_content
            }

        except Exception as e:
            self.logger.error(f"Error generating daily report: {e}")
            return {}

    def _generate_weekly_report(self, trade_date: str) -> Dict[str, Any]:
        """
        生成周报

        Args:
            trade_date: 当前日期（周一）

        Returns:
            Dict: 周报
        """
        try:
            # 计算上周的日期范围
            current_date = datetime.strptime(trade_date, '%Y-%m-%d')
            last_monday = current_date - timedelta(days=7)
            last_friday = last_monday + timedelta(days=4)

            start_date = last_monday.strftime('%Y-%m-%d')
            end_date = last_friday.strftime('%Y-%m-%d')

            # 获取上周所有交易日
            trading_days = TimeUtils.get_trade_date_range(start_date, end_date)

            # 统计数据
            total_stocks = 0
            total_trades = 0
            total_profit_loss = 0
            winning_days = 0

            for day in trading_days:
                stock_pool = db_manager.get_stock_pool(day)
                total_stocks += len(stock_pool)

                profit_loss = self._calculate_daily_profit_loss(day)
                total_profit_loss += profit_loss

                if profit_loss > 0:
                    winning_days += 1

            # 计算周胜率
            weekly_win_rate = winning_days / len(trading_days) if trading_days else 0

            # 生成周报内容
            report_content = f"""【上周周报】({start_date} 至 {end_date})

【总体表现】
• 交易日：{len(trading_days)}天
• 选股总数：{total_stocks}只
• 盈利天数：{winning_days}天
• 周胜率：{weekly_win_rate:.1%}
• 总收益：{total_profit_loss:+.2%}

【每日明细】
"""

            for day in trading_days:
                day_profit_loss = self._calculate_daily_profit_loss(day)
                day_stocks = db_manager.get_stock_pool(day)
                report_content += f"• {day}: {len(day_stocks)}只标的, 收益{day_profit_loss:+.2%}\n"

            return {
                'week_start': start_date,
                'week_end': end_date,
                'trading_days': len(trading_days),
                'total_stocks': total_stocks,
                'winning_days': winning_days,
                'weekly_win_rate': weekly_win_rate,
                'total_profit_loss': total_profit_loss,
                'report_content': report_content
            }

        except Exception as e:
            self.logger.error(f"Error generating weekly report: {e}")
            return {}

    def _get_trade_records(self, trade_date: str) -> List[Dict[str, Any]]:
        """
        获取交易记录

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 交易记录列表
        """
        try:
            # 这里应该从数据库读取交易记录
            # 简化处理：返回空列表
            return []

        except Exception as e:
            self.logger.error(f"Error getting trade records: {e}")
            return []

    def _calculate_daily_profit_loss(self, trade_date: str) -> float:
        """
        计算当日收益

        Args:
            trade_date: 交易日期

        Returns:
            float: 收益率
        """
        try:
            # 获取当日选股结果
            stock_pool = db_manager.get_stock_pool(trade_date)
            if not stock_pool:
                return 0.0

            # 获取次日数据计算收益
            next_day = TimeUtils.get_next_trading_day(
                datetime.strptime(trade_date, '%Y-%m-%d'),
                1
            ).strftime('%Y-%m-%d')

            next_market_data = db_manager.get_market_data(next_day)

            if not next_market_data:
                return 0.0

            # 计算平均收益
            profit_losses = []

            for stock in stock_pool:
                stock_code = stock.get('stock_code')
                target_price = stock.get('target_price', 0)

                # 找到次日价格
                next_stock = next((s for s in next_market_data
                                 if s.get('stock_code') == stock_code), None)

                if next_stock and target_price > 0:
                    next_price = next_stock.get('current_price', 0)
                    profit_loss_pct = (next_price - target_price) / target_price
                    profit_losses.append(profit_loss_pct)

            # 返回平均收益
            if profit_losses:
                return np.mean(profit_losses)
            return 0.0

        except Exception as e:
            self.logger.error(f"Error calculating daily profit loss: {e}")
            return 0.0

    def _calculate_win_rate(self, trade_date: str) -> float:
        """
        计算胜率

        Args:
            trade_date: 交易日期

        Returns:
            float: 胜率
        """
        try:
            # 获取最近30个交易日的数据
            current_date = datetime.strptime(trade_date, '%Y-%m-%d')
            start_date = (current_date - timedelta(days=60)).strftime('%Y-%m-%d')

            trading_days = TimeUtils.get_trade_date_range(start_date, trade_date)

            winning_days = 0
            total_days = 0

            for day in trading_days[-30:]:  # 最近30个交易日
                profit_loss = self._calculate_daily_profit_loss(day)
                if profit_loss != 0:
                    total_days += 1
                    if profit_loss > 0:
                        winning_days += 1

            win_rate = winning_days / total_days if total_days > 0 else 0
            return win_rate

        except Exception as e:
            self.logger.error(f"Error calculating win rate: {e}")
            return 0.0

    def _calculate_max_drawdown(self, trade_date: str) -> float:
        """
        计算最大回撤

        Args:
            trade_date: 交易日期

        Returns:
            float: 最大回撤
        """
        try:
            # 获取最近30个交易日的收益序列
            current_date = datetime.strptime(trade_date, '%Y-%m-%d')
            start_date = (current_date - timedelta(days=60)).strftime('%Y-%m-%d')

            trading_days = TimeUtils.get_trade_date_range(start_date, trade_date)

            profit_losses = []
            for day in trading_days[-30:]:
                profit_loss = self._calculate_daily_profit_loss(day)
                if profit_loss != 0:
                    profit_losses.append(profit_loss)

            if not profit_losses:
                return 0.0

            # 计算累计收益
            cumulative_returns = np.cumsum(profit_losses)

            # 计算最大回撤
            peak = np.maximum.accumulate(cumulative_returns)
            drawdown = (peak - cumulative_returns) / (peak + 1e-6)
            max_drawdown = np.max(drawdown)

            return max_drawdown

        except Exception as e:
            self.logger.error(f"Error calculating max drawdown: {e}")
            return 0.0

    def _identify_market_environment(self, trade_date: str) -> str:
        """
        识别市场环境

        Args:
            trade_date: 交易日期

        Returns:
            str: 市场类型
        """
        try:
            market_data = db_manager.get_market_data(trade_date)
            if not market_data:
                return 'unknown'

            from utils.data_utils import data_utils
            threshold = self.agent_config.get('market_environment', {}).get('market_type_threshold', {})
            return data_utils.identify_market_environment(market_data, threshold)

        except Exception as e:
            self.logger.error(f"Error identifying market environment: {e}")
            return 'unknown'

    def _format_daily_report(self, trade_date: str, market_env: str,
                           stock_pool_count: int, push_count: int,
                           trade_count: int, win_rate: float,
                           profit_loss: float, max_drawdown: float) -> str:
        """
        格式化每日报告

        Args:
            trade_date: 交易日期
            market_env: 市场环境
            stock_pool_count: 选股数量
            push_count: 推送数量
            trade_count: 交易数量
            win_rate: 胜率
            profit_loss: 收益
            max_drawdown: 最大回撤

        Returns:
            str: 格式化的报告内容
        """
        report = f"""【每日复盘】({trade_date})

【市场环境】
• 市场类型：{market_env}
• 选股数量：{stock_pool_count}只
• 推送情况：{'成功' if push_count > 0 else '失败'}
• 交易数量：{trade_count}只

【收益统计】
• 当日收益：{profit_loss:+.2%}
• 历史胜率：{win_rate:.1%}
• 最大回撤：{max_drawdown:.2%}

【策略表现】
• 单日亏损控制：{'达标' if profit_loss >= -self.max_daily_loss else '超标'}
• 仓位管理：{'合规' if stock_pool_count <= 3 else '需调整'}
• 风控执行：{'有效' if max_drawdown < 0.05 else '需优化'}

【改进建议】
"""

        # 根据表现生成建议
        if profit_loss < -self.max_daily_loss:
            report += "• 当日亏损超标，建议优化止损策略\n"

        if win_rate < 0.5:
            report += "• 胜率偏低，建议优化选股条件\n"

        if max_drawdown > 0.05:
            report += "• 回撤较大，建议加强风控管理\n"

        if stock_pool_count == 0:
            report += "• 今日无选股结果，建议放宽筛选条件\n"

        if profit_loss > 0:
            report += "• 今日表现良好，继续保持\n"

        return report

    def _save_daily_report(self, report: Dict[str, Any], trade_date: str):
        """
        保存每日报告到数据库

        Args:
            report: 报告数据
            trade_date: 交易日期
        """
        try:
            report_data = {
                'trade_date': trade_date,
                'market_environment': report.get('market_environment', ''),
                'stock_pool_count': report.get('stock_pool_count', 0),
                'push_count': report.get('push_count', 0),
                'trade_count': report.get('trade_count', 0),
                'win_rate': report.get('win_rate', 0),
                'profit_loss': report.get('profit_loss', 0),
                'max_drawdown': report.get('max_drawdown', 0),
                'report_content': report.get('report_content', '')
            }

            db_manager.insert_daily_report(report_data)

        except Exception as e:
            self.logger.error(f"Error saving daily report: {e}")

    def get_daily_report(self) -> Dict[str, Any]:
        """
        获取每日复盘报告

        Returns:
            Dict: 每日复盘报告
        """
        return self.daily_report

    def get_weekly_report(self) -> Dict[str, Any]:
        """
        获取周报

        Returns:
            Dict: 周报
        """
        return self.weekly_report

    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        获取绩效汇总

        Args:
            days: 统计天数

        Returns:
            Dict: 绩效汇总
        """
        try:
            recent_reports = db_manager.get_recent_reports(days)

            if not recent_reports:
                return {}

            # 计算汇总数据
            total_stocks = sum(r.get('stock_pool_count', 0) for r in recent_reports)
            total_profit_loss = sum(r.get('profit_loss', 0) for r in recent_reports)
            avg_win_rate = np.mean([r.get('win_rate', 0) for r in recent_reports if r.get('win_rate')])

            # 找到最大回撤
            max_drawdown = max(r.get('max_drawdown', 0) for r in recent_reports)

            return {
                'period_days': len(recent_reports),
                'total_stocks': total_stocks,
                'avg_stocks_per_day': total_stocks / len(recent_reports) if recent_reports else 0,
                'total_profit_loss': total_profit_loss,
                'avg_win_rate': avg_win_rate,
                'max_drawdown': max_drawdown,
                'best_day': max(recent_reports, key=lambda x: x.get('profit_loss', 0)) if recent_reports else None,
                'worst_day': min(recent_reports, key=lambda x: x.get('profit_loss', 0)) if recent_reports else None
            }

        except Exception as e:
            self.logger.error(f"Error getting performance summary: {e}")
            return {}
