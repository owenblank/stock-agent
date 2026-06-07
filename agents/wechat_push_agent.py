"""
微信推送智能体
负责生成推送内容和调用微信API
"""

from agents.base_agent import BaseAgent
from utils.db_utils import db_manager
from utils.time_utils import TimeUtils
from utils.api_utils import WechatAPI
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


class WechatPushAgent(BaseAgent):
    """微信推送智能体"""

    def __init__(self, name: str = "wechat_pusher",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化微信推送智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 获取微信配置
        wechat_config = self.agent_config.get('wechat', {})
        self.appid = wechat_config.get('appid', '')
        self.appsecret = wechat_config.get('appsecret', '')
        self.template_id = wechat_config.get('template_id', '')

        # 获取推送配置
        push_config = wechat_config.get('push', {})
        self.push_deadline = push_config.get('deadline', "14:45:00")
        self.retry_times = push_config.get('retry_times', 2)
        self.final_retry_time = push_config.get('final_retry_time', "14:44:30")
        self.max_stocks_per_message = push_config.get('max_stocks_per_message', 10)

        # 初始化微信API
        self.wechat_api = None
        if self.appid and self.appsecret:
            self.wechat_api = WechatAPI(self.appid, self.appsecret)

        # 推送结果
        self.push_result = {}

        # 免责声明
        self.disclaimer = (
            "【免责声明】本推荐由量化系统自动生成，仅供参考学习，不构成投资建议。 "
            "股市有风险，投资需谨慎。请根据自身风险承受能力理性投资，盈亏自负。"
        )

        self.logger.info("WeChat push agent initialized")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'WECHAT_PUSH_REQUEST':
            return self._handle_wechat_push_request(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_wechat_push_request(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理微信推送请求

        Args:
            message: 微信推送请求消息

        Returns:
            Dict: 推送结果
        """
        try:
            trade_date = message.get('trade_date')
            if not trade_date:
                trade_date = TimeUtils.get_current_trade_date()

            self.logger.info(f"Starting WeChat push for {trade_date}")

            # 获取最终选股结果
            final_stocks = message.get('final_stocks', [])

            # 检查推送时间
            current_time = datetime.now()
            time_str = current_time.strftime("%H:%M:%S")

            if not TimeUtils.validate_push_time(self.push_deadline):
                self.logger.warning(f"Past push deadline ({self.push_deadline}), skipping push")
                return self._create_success_response(
                    message="已过推送截止时间，跳过推送",
                    push_success=False,
                    push_time=time_str,
                    reason="timeout"
                )

            # 生成推送内容
            push_content = self._generate_push_content(final_stocks, trade_date)

            if not push_content:
                return self._create_error_response(
                    error_code="PUSH_CONTENT_EMPTY",
                    error_message="推送内容为空"
                )

            # 执行推送
            push_success = self._execute_push(push_content, final_stocks, trade_date)

            # 记录推送日志
            self._save_push_log(trade_date, push_content, push_success)

            self.push_result = {
                'push_success': push_success,
                'push_time': time_str,
                'stock_count': len(final_stocks),
                'push_content': push_content
            }

            if push_success:
                return self._create_success_response(
                    message="微信推送成功",
                    push_success=True,
                    push_time=time_str,
                    stock_count=len(final_stocks)
                )
            else:
                return self._create_error_response(
                    error_code="PUSH_FAILED",
                    error_message="微信推送失败",
                    push_success=False,
                    push_time=time_str
                )

        except Exception as e:
            self.logger.error(f"Error in WeChat push: {e}")
            return self._create_error_response(
                error_code="WECHAT_PUSH_ERROR",
                error_message=str(e)
            )

    def _generate_push_content(self, stocks: List[Dict[str, Any]],
                             trade_date: str) -> Dict[str, Any]:
        """
        生成推送内容

        Args:
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            Dict: 推送内容
        """
        try:
            if not stocks:
                # 生成空仓通知
                return self._generate_empty_position_notice(trade_date)

            # 按买点信号分类
            best_stocks = [s for s in stocks if s.get('buy_signal') == 'best']
            good_stocks = [s for s in stocks if s.get('buy_signal') == 'good']
            normal_stocks = [s for s in stocks if s.get('buy_signal') == 'normal']

            # 生成标题
            title = f"📈 {trade_date} 尾盘选股推荐"

            # 生成摘要
            summary = f"今日精选{len(stocks)}只标的，其中最佳买点{len(best_stocks)}只"

            # 生成详细内容
            content_parts = []

            # 1. 最佳买点
            if best_stocks:
                content_parts.append("【最佳买点】")
                for stock in best_stocks[:3]:
                    content_parts.append(self._format_stock_info(stock, detail=True))

            # 2. 次佳买点
            if good_stocks:
                content_parts.append("\n【次佳买点】")
                for stock in good_stocks[:2]:
                    content_parts.append(self._format_stock_info(stock))

            # 3. 常规买点
            if normal_stocks:
                content_parts.append("\n【常规买点】")
                for stock in normal_stocks[:2]:
                    content_parts.append(self._format_stock_info(stock))

            # 4. 风控建议
            content_parts.append("\n【风控建议】")
            content_parts.append(f"• 单只仓位≤{self.agent_config.get('strategy', {}).get('position', {}).get('max_single', 0.1):.0%}")
            content_parts.append(f"• 总持仓≤{self.agent_config.get('strategy', {}).get('position', {}).get('max_total', 3)}只")
            content_parts.append("• 止盈3%-8%，止损3%")

            # 5. 免责声明
            content_parts.append(f"\n{self.disclaimer}")

            # 合并内容
            full_content = "\n".join(content_parts)

            return {
                'title': title,
                'summary': summary,
                'content': full_content,
                'stock_count': len(stocks),
                'best_count': len(best_stocks),
                'good_count': len(good_stocks),
                'stocks': stocks
            }

        except Exception as e:
            self.logger.error(f"Error generating push content: {e}")
            return {}

    def _generate_empty_position_notice(self, trade_date: str) -> Dict[str, Any]:
        """
        生成空仓通知

        Args:
            trade_date: 交易日期

        Returns:
            Dict: 空仓通知内容
        """
        title = f"⚪ {trade_date} 空仓通知"
        content = f"""【空仓通知】

今日市场未找到符合SDD选股策略的标的，建议空仓观望。

【原因分析】
• 市场环境不符合选股条件
• 涨幅、量比、换手率等指标未达标
• K线形态不满足买入条件

【操作建议】
• 控制仓位，耐心等待机会
• 关注市场变化，等待明确信号
• 避免情绪化交易

{self.disclaimer}"""

        return {
            'title': title,
            'summary': '今日无符合条件标的，建议空仓',
            'content': content,
            'stock_count': 0,
            'is_empty': True
        }

    def _format_stock_info(self, stock: Dict[str, Any], detail: bool = False) -> str:
        """
        格式化股票信息

        Args:
            stock: 股票数据
            detail: 是否显示详细信息

        Returns:
            str: 格式化的股票信息
        """
        try:
            stock_code = stock.get('stock_code', '')
            stock_name = stock.get('stock_name', '')
            current_price = stock.get('current_price', 0)
            price_change_pct = stock.get('price_change_pct', 0)
            volume_ratio = stock.get('volume_ratio', 0)
            turnover_rate = stock.get('turnover_rate', 0)
            position_pct = stock.get('position_pct', 0)

            # 基本信息
            info = f"{stock_name}({stock_code}) {current_price:.2f}元 {price_change_pct:+.2f}%"

            if detail:
                # 详细信息
                take_profit_prices = stock.get('take_profit_prices', [])
                stop_loss_price = stock.get('stop_loss_price', 0)

                info += f"\n  量比:{volume_ratio:.1f} 换手:{turnover_rate:.1f}% 仓位:{position_pct:.0%}"

                if take_profit_prices:
                    info += f"\n  止盈:{take_profit_prices[0]:.2f}元"
                if stop_loss_price > 0:
                    info += f" 止损:{stop_loss_price:.2f}元"

            return info

        except Exception as e:
            self.logger.error(f"Error formatting stock info: {e}")
            return f"股票信息格式化错误"

    def _execute_push(self, push_content: Dict[str, Any],
                     stocks: List[Dict[str, Any]], trade_date: str) -> bool:
        """
        执行推送

        Args:
            push_content: 推送内容
            stocks: 股票列表
            trade_date: 交易日期

        Returns:
            bool: 推送是否成功
        """
        try:
            if not self.wechat_api:
                self.logger.warning("WeChat API not configured, simulating push")
                # 模拟推送成功
                return True

            # 获取接收用户列表（这里简化处理，实际应该从配置或数据库读取）
            openids = self._get_recipient_openids()

            if not openids:
                self.logger.warning("No recipients configured")
                return False

            # 构建模板消息数据
            template_data = {
                'first': {
                    'value': push_content['title'],
                },
                'keyword1': {
                    'value': push_content['summary'],
                },
                'keyword2': {
                    'value': f"{len(stocks)}只",
                },
                'keyword3': {
                    'value': trade_date,
                },
                'remark': {
                    'value': self.disclaimer,
                }
            }

            # 执行推送（支持重试）
            for attempt in range(self.retry_times):
                try:
                    # 检查是否超过最后重试时间
                    current_time = datetime.now()
                    if not TimeUtils.validate_push_time(self.final_retry_time):
                        self.logger.warning(f"Past final retry time ({self.final_retry_time}), stopping retry")
                        break

                    # 批量推送
                    success_count = self.wechat_api.send_template_message_batch(
                        openids=openids,
                        template_id=self.template_id,
                        data=template_data
                    )

                    if success_count > 0:
                        self.logger.info(f"Push succeeded on attempt {attempt + 1}: {success_count}/{len(openids)}")
                        return True

                except Exception as e:
                    self.logger.warning(f"Push attempt {attempt + 1} failed: {e}")
                    if attempt < self.retry_times - 1:
                        continue

            return False

        except Exception as e:
            self.logger.error(f"Error executing push: {e}")
            return False

    def _get_recipient_openids(self) -> List[str]:
        """
        获取接收者OpenID列表

        Returns:
            List[str]: OpenID列表
        """
        try:
            # 这里应该从配置文件或数据库读取
            # 简化处理：从环境变量读取
            openid_str = os.getenv('WECHAT_OPENIDS', '')
            if openid_str:
                return [oid.strip() for oid in openid_str.split(',') if oid.strip()]
            return []

        except Exception as e:
            self.logger.error(f"Error getting recipient openids: {e}")
            return []

    def _save_push_log(self, trade_date: str, push_content: Dict[str, Any],
                      push_success: bool):
        """
        保存推送日志

        Args:
            trade_date: 交易日期
            push_content: 推送内容
            push_success: 推送是否成功
        """
        try:
            log_data = {
                'trade_date': trade_date,
                'push_time': datetime.now().isoformat(),
                'stock_count': push_content.get('stock_count', 0),
                'push_content': push_content.get('content', ''),
                'status': 'success' if push_success else 'failed',
                'error_message': None if push_success else '推送失败'
            }

            db_manager.insert_push_log(log_data)

        except Exception as e:
            self.logger.error(f"Error saving push log: {e}")

    def get_push_result(self) -> Dict[str, Any]:
        """
        获取推送结果

        Returns:
            Dict: 推送结果
        """
        return self.push_result

    def test_push(self, test_content: str = "测试消息") -> bool:
        """
        测试推送

        Args:
            test_content: 测试内容

        Returns:
            bool: 测试是否成功
        """
        try:
            if not self.wechat_api:
                self.logger.warning("WeChat API not configured, test push simulated")
                return True

            openids = self._get_recipient_openids()
            if not openids:
                self.logger.warning("No recipients configured for test")
                return False

            template_data = {
                'first': {'value': '【测试消息】'},
                'keyword1': {'value': test_content},
                'keyword2': {'value': '测试'},
                'keyword3': {'value': datetime.now().strftime('%Y-%m-%d')},
                'remark': {'value': '这是一条测试消息'}
            }

            success_count = self.wechat_api.send_template_message_batch(
                openids=openids,
                template_id=self.template_id,
                data=template_data
            )

            return success_count > 0

        except Exception as e:
            self.logger.error(f"Error in test push: {e}")
            return False
