"""
风控智能体
负责黑名单校验、仓位控制和风险管理
"""

from agents.base_agent import BaseAgent
from utils.db_utils import db_manager
from utils.time_utils import TimeUtils
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class RiskControlAgent(BaseAgent):
    """风控智能体"""

    def __init__(self, name: str = "risk_controller",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化风控智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 获取风控配置
        risk_config = self.agent_config.get('risk_control', {})
        self.take_profit_config = risk_config.get('take_profit', {})
        self.stop_loss_config = risk_config.get('stop_loss', {})
        self.position_config = risk_config.get('position_management', {})

        # 获取仓位配置
        strategy_config = self.agent_config.get('strategy', {}).get('position', {})
        self.max_single_position = strategy_config.get('max_single', 0.1)
        self.max_total_positions = strategy_config.get('max_total', 3)
        self.max_daily_loss = strategy_config.get('max_daily_loss', 0.02)

        # 风控结果
        self.risk_assessment = {}

        self.logger.info("Risk control agent initialized")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'RISK_CONTROL_REQUEST':
            return self._handle_risk_control_request(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_risk_control_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理风控请求

        Args:
            message: 风控请求消息

        Returns:
            Dict: 风控结果
        """
        try:
            trade_date = message.get('trade_date')
            if not trade_date:
                trade_date = TimeUtils.get_current_trade_date()

            self.logger.info(f"Starting risk control for {trade_date}")

            # 获取选股结果
            selected_stocks = message.get('selected_stocks', [])
            if not selected_stocks:
                return self._create_success_response(
                    message="没有需要风控的股票",
                    final_stocks=[],
                    risk_assessment={},
                    trade_date=trade_date
                )

            self.logger.info(f"Risk controlling {len(selected_stocks)} stocks")

            # 执行风控检查
            final_stocks = []
            risk_details = {}

            for stock in selected_stocks:
                stock_risk = self._assess_stock_risk(stock, trade_date)
                risk_details[stock.get('stock_code')] = stock_risk

                # 如果通过风控检查，加入最终列表
                if stock_risk['passed']:
                    final_stocks.append(stock)

            # 检查总仓位限制
            final_stocks = self._check_total_position_limit(final_stocks)

            # 生成风控建议
            risk_recommendations = self._generate_risk_recommendations(final_stocks)

            # 保存到数据库
            if final_stocks:
                self._save_stock_pool(final_stocks, trade_date)

            self.risk_assessment = {
                'total_checked': len(selected_stocks),
                'total_passed': len(final_stocks),
                'risk_details': risk_details,
                'recommendations': risk_recommendations
            }

            self.logger.info(f"Risk control completed: {len(final_stocks)} stocks passed")

            return self._create_success_response(
                message="风控检查完成",
                final_stocks=final_stocks,
                risk_assessment=self.risk_assessment,
                trade_date=trade_date
            )

        except Exception as e:
            self.logger.error(f"Error in risk control: {e}")
            return self._create_error_response(
                error_code="RISK_CONTROL_ERROR",
                error_message=str(e)
            )

    def _assess_stock_risk(self, stock: Dict[str, Any],
                          trade_date: str) -> Dict[str, Any]:
        """
        评估单只股票风险

        Args:
            stock: 股票数据
            trade_date: 交易日期

        Returns:
            Dict: 风险评估结果
        """
        try:
            stock_code = stock.get('stock_code')
            risk_factors = []
            risk_level = 'low'

            # 1. 检查黑名单
            blacklist = db_manager.get_blacklist()
            blacklist_codes = {b.get('stock_code') for b in blacklist}

            if stock_code in blacklist_codes:
                risk_factors.append({
                    'type': 'blacklist',
                    'severity': 'critical',
                    'description': '股票在黑名单中'
                })
                risk_level = 'critical'

            # 2. 检查仓位
            position_pct = stock.get('position_pct', 0)
            if position_pct > self.max_single_position:
                risk_factors.append({
                    'type': 'position',
                    'severity': 'high',
                    'description': f'建议仓位{position_pct:.1%}超过最大限制{self.max_single_position:.1%}'
                })
                risk_level = 'high'

            # 3. 检查止损幅度
            current_price = stock.get('current_price', 0)
            stop_loss_price = stock.get('stop_loss_price', 0)
            if stop_loss_price > 0:
                loss_pct = (stop_loss_price - current_price) / current_price
                if loss_pct < -0.05:  # 止损幅度超过5%
                    risk_factors.append({
                        'type': 'stop_loss',
                        'severity': 'medium',
                        'description': f'止损幅度{loss_pct:.1%}较大'
                    })
                    if risk_level == 'low':
                        risk_level = 'medium'

            # 4. 检查买点信号
            buy_signal = stock.get('buy_signal', 'normal')
            if buy_signal == 'normal':
                risk_factors.append({
                    'type': 'buy_signal',
                    'severity': 'low',
                    'description': '买点信号一般'
                })

            # 5. 检查换手率
            turnover_rate = stock.get('turnover_rate', 0)
            if turnover_rate > 15:
                risk_factors.append({
                    'type': 'turnover',
                    'severity': 'medium',
                    'description': f'换手率{turnover_rate:.1f}%过高'
                })
                if risk_level == 'low':
                    risk_level = 'medium'

            # 6. 检查量比
            volume_ratio = stock.get('volume_ratio', 0)
            if volume_ratio < 1.0:
                risk_factors.append({
                    'type': 'volume_ratio',
                    'severity': 'low',
                    'description': f'量比{volume_ratio:.1f}偏低'
                })

            # 判断是否通过风控
            passed = True
            for factor in risk_factors:
                if factor['severity'] in ['critical', 'high']:
                    passed = False
                    break

            return {
                'stock_code': stock_code,
                'passed': passed,
                'risk_level': risk_level,
                'risk_factors': risk_factors,
                'recommendation': self._get_risk_recommendation(risk_level, passed)
            }

        except Exception as e:
            self.logger.error(f"Error assessing stock risk: {e}")
            return {
                'stock_code': stock.get('stock_code'),
                'passed': False,
                'risk_level': 'error',
                'risk_factors': [],
                'recommendation': '风险评估失败'
            }

    def _check_total_position_limit(self, stocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        检查总仓位限制

        Args:
            stocks: 股票列表

        Returns:
            List[Dict]: 调整后的股票列表
        """
        try:
            if len(stocks) <= self.max_total_positions:
                return stocks

            # 按优先级排序
            # 优先级：最佳买点 > 次佳买点 > 常规买点
            buy_signal_priority = {
                'best': 3,
                'good': 2,
                'normal': 1
            }

            sorted_stocks = sorted(
                stocks,
                key=lambda x: (
                    buy_signal_priority.get(x.get('buy_signal', 'normal'), 0),
                    x.get('position_pct', 0)
                ),
                reverse=True
            )

            # 只保留前N只
            final_stocks = sorted_stocks[:self.max_total_positions]

            self.logger.info(f"Position limit applied: {len(stocks)} -> {len(final_stocks)}")
            return final_stocks

        except Exception as e:
            self.logger.error(f"Error checking position limit: {e}")
            return stocks[:self.max_total_positions]

    def _generate_risk_recommendations(self, stocks: List[Dict[str, Any]]) -> List[str]:
        """
        生成风控建议

        Args:
            stocks: 股票列表

        Returns:
            List[str]: 风控建议列表
        """
        recommendations = []

        if not stocks:
            recommendations.append("今日无可选股票，建议空仓观望")
            return recommendations

        # 总体建议
        recommendations.append(f"今日推荐{len(stocks)}只股票，建议分散投资")

        # 单只股票建议
        for stock in stocks:
            stock_code = stock.get('stock_code')
            stock_name = stock.get('stock_name')
            position_pct = stock.get('position_pct', 0)

            # 仓位建议
            if position_pct > 0.08:
                recommendations.append(
                    f"{stock_name}({stock_code})建议仓位较高{position_pct:.1%}，注意控制风险"
                )

            # 止盈止损建议
            take_profit_prices = stock.get('take_profit_prices', [])
            stop_loss_price = stock.get('stop_loss_price', 0)

            if take_profit_prices and stop_loss_price:
                recommendations.append(
                    f"{stock_name}({stock_code})建议止盈{take_profit_prices[0]:.2f}元，"
                    f"止损{stop_loss_price:.2f}元"
                )

        # 风险提示
        recommendations.append("严格执行止盈止损，避免情绪化交易")
        recommendations.append("单日亏损超过2%时建议停止交易")

        return recommendations

    def _get_risk_recommendation(self, risk_level: str, passed: bool) -> str:
        """
        获取风险建议

        Args:
            risk_level: 风险等级
            passed: 是否通过风控

        Returns:
            str: 风险建议
        """
        if not passed:
            return "建议剔除"

        if risk_level == 'low':
            return "可以买入"
        elif risk_level == 'medium':
            return "谨慎买入"
        elif risk_level == 'high':
            return "建议减仓"
        else:
            return "风险未知"

    def _save_stock_pool(self, stocks: List[Dict[str, Any]], trade_date: str):
        """
        保存股票池到数据库

        Args:
            stocks: 股票列表
            trade_date: 交易日期
        """
        try:
            pool_data = []
            for stock in stocks:
                pool_item = {
                    'trade_date': trade_date,
                    'stock_code': stock.get('stock_code'),
                    'stock_name': stock.get('stock_name'),
                    'select_reason': stock.get('buy_signal_desc', ''),
                    'position_size': stock.get('position_size', 0),
                    'target_price': stock.get('take_profit_prices', [0])[0] if stock.get('take_profit_prices') else 0,
                    'stop_loss_price': stock.get('stop_loss_price', 0),
                    'take_profit_price': stock.get('take_profit_prices', [0, 0, 0])[2] if len(stock.get('take_profit_prices', [])) > 2 else 0,
                    'risk_level': stock.get('risk_level', 'unknown')
                }
                pool_data.append(pool_item)

            count = db_manager.insert_stock_pool(pool_data)
            self.logger.info(f"Saved {count} stocks to pool")

        except Exception as e:
            self.logger.error(f"Error saving stock pool: {e}")

    def get_risk_assessment(self) -> Dict[str, Any]:
        """
        获取风控评估结果

        Returns:
            Dict: 风控评估结果
        """
        return self.risk_assessment

    def calculate_portfolio_risk(self, positions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        计算组合风险

        Args:
            positions: 持仓列表

        Returns:
            Dict: 组合风险指标
        """
        try:
            if not positions:
                return {
                    'total_position': 0,
                    'concentration_risk': 'low',
                    'max_drawdown_risk': 0,
                    'recommendation': '空仓'
                }

            total_position = sum(p.get('position_pct', 0) for p in positions)

            # 集中度风险
            if len(positions) == 1:
                concentration_risk = 'high'
            elif len(positions) == 2:
                concentration_risk = 'medium'
            else:
                concentration_risk = 'low'

            # 最大回撤风险（简化计算）
            max_drawdown_risk = max(p.get('position_pct', 0) * 0.05 for p in positions)  # 假设单只最大亏损5%

            return {
                'total_position': total_position,
                'concentration_risk': concentration_risk,
                'max_drawdown_risk': max_drawdown_risk,
                'recommendation': self._get_portfolio_recommendation(total_position, concentration_risk)
            }

        except Exception as e:
            self.logger.error(f"Error calculating portfolio risk: {e}")
            return {}

    def _get_portfolio_recommendation(self, total_position: float, concentration_risk: str) -> str:
        """
        获取组合建议

        Args:
            total_position: 总仓位
            concentration_risk: 集中度风险

        Returns:
            str: 组合建议
        """
        if total_position > 0.3:
            return "总仓位过高，建议减仓"
        elif concentration_risk == 'high':
            return "集中度过高，建议分散"
        elif total_position > 0.2:
            return "总仓位适中，注意控制风险"
        else:
            return "仓位合理，可以持有"
