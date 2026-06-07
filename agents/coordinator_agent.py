"""
协调者智能体
负责任务调度和智能体协调
"""

from agents.base_agent import BaseAgent
from utils.time_utils import TimeUtils
from utils.db_utils import db_manager
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class CoordinatorAgent(BaseAgent):
    """协调者智能体"""

    def __init__(self, name: str = "coordinator",
                 agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化协调者智能体

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__(name=name, agent_config=agent_config)

        # 从配置中获取定时任务时间
        schedule_config = self.agent_config.get('system', {}).get('schedule', {})
        self.pre_start_time = schedule_config.get('pre_start', "14:29:00")
        self.data_collect_time = schedule_config.get('data_collect', "14:30:00")
        self.push_deadline = schedule_config.get('push_deadline', "14:45:00")
        self.report_time = schedule_config.get('report_time', "15:10:00")

        # 获取推送配置
        push_config = self.agent_config.get('wechat', {}).get('push', {})
        self.push_retry_times = push_config.get('retry_times', 2)
        self.final_retry_time = push_config.get('final_retry_time', "14:44:30")

        # 智能体引用
        self.data_collector = None
        self.stock_selector = None
        self.risk_controller = None
        self.wechat_pusher = None
        self.reporter = None

        # 任务状态
        self.task_state = {
            'current_date': None,
            'data_collected': False,
            'stocks_selected': False,
            'pushed': False,
            'report_generated': False,
            'last_error': None
        }

        self.logger.info("Coordinator agent initialized")

    def set_agents(self, data_collector, stock_selector,
                   risk_controller, wechat_pusher, reporter):
        """
        设置智能体引用

        Args:
            data_collector: 数据采集智能体
            stock_selector: 选股智能体
            risk_controller: 风控智能体
            wechat_pusher: 微信推送智能体
            reporter: 复盘智能体
        """
        self.data_collector = data_collector
        self.stock_selector = stock_selector
        self.risk_controller = risk_controller
        self.wechat_pusher = wechat_pusher
        self.reporter = reporter
        self.logger.info("Agent references set successfully")

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        message_type = message.get('type')

        if message_type == 'TIMER_TRIGGER':
            return self._handle_timer_trigger(message)
        elif message_type == 'STATUS_QUERY':
            return self._handle_status_query(message)
        elif message_type == 'MANUAL_TRIGGER':
            return self._handle_manual_trigger(message)
        elif message_type == 'AGENT_RESPONSE':
            return self._handle_agent_response(message)
        else:
            return self._create_error_response(
                error_code="UNKNOWN_MESSAGE_TYPE",
                error_message=f"未知的消息类型: {message_type}"
            )

    def _handle_timer_trigger(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理定时器触发消息

        Args:
            message: 定时器消息

        Returns:
            Dict: 处理结果
        """
        trigger_time = message.get('trigger_time')
        current_time = datetime.now()

        self.logger.info(f"Timer triggered at {trigger_time}")

        # 检查是否为交易日
        if not TimeUtils.is_trading_day(current_time):
            self.logger.info("Not a trading day, skipping tasks")
            return self._create_success_response(
                message="非交易日，跳过任务",
                action_taken="skipped"
            )

        # 根据触发时间执行相应任务
        if trigger_time == self.pre_start_time:
            return self._execute_pre_start_tasks()
        elif trigger_time == self.data_collect_time:
            return self._execute_data_collection()
        elif trigger_time == self.report_time:
            return self._execute_report_generation()
        else:
            return self._create_error_response(
                error_code="UNKNOWN_TRIGGER_TIME",
                error_message=f"未知的触发时间: {trigger_time}"
            )

    def _handle_status_query(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理状态查询消息

        Args:
            message: 状态查询消息

        Returns:
            Dict: 当前状态
        """
        return self._create_success_response(
            task_state=self.task_state,
            current_time=datetime.now().isoformat()
        )

    def _handle_manual_trigger(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理手动触发消息

        Args:
            message: 手动触发消息

        Returns:
            Dict: 处理结果
        """
        task = message.get('task')

        if task == 'full_pipeline':
            return self._execute_full_pipeline()
        elif task == 'data_collection':
            return self._execute_data_collection()
        elif task == 'stock_selection':
            return self._execute_stock_selection()
        elif task == 'wechat_push':
            return self._execute_wechat_push()
        elif task == 'report_generation':
            return self._execute_report_generation()
        else:
            return self._create_error_response(
                error_code="UNKNOWN_TASK",
                error_message=f"未知的任务: {task}"
            )

    def _handle_agent_response(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理智能体响应消息

        Args:
            message: 智能体响应消息

        Returns:
            Dict: 处理结果
        """
        agent_name = message.get('from_agent')
        response_status = message.get('status')

        self.logger.info(f"Received response from {agent_name}: {response_status}")

        # 更新任务状态
        if agent_name == 'data_collector' and response_status == 'success':
            self.task_state['data_collected'] = True
            # 数据采集完成后自动启动选股
            return self._execute_stock_selection()

        elif agent_name == 'stock_selector' and response_status == 'success':
            self.task_state['stocks_selected'] = True
            # 选股完成后自动启动风控
            return self._execute_risk_control()

        elif agent_name == 'risk_controller' and response_status == 'success':
            # 风控完成后自动启动推送
            return self._execute_wechat_push()

        elif agent_name == 'wechat_pusher':
            self.task_state['pushed'] = True
            if response_status == 'success':
                self.logger.info("WeChat push completed successfully")
            else:
                self.logger.error(f"WeChat push failed: {message.get('error_message')}")
                self.task_state['last_error'] = message.get('error_message')

            return self._create_success_response(message="推送流程完成")

        elif agent_name == 'reporter':
            self.task_state['report_generated'] = True
            self.logger.info("Report generation completed")
            return self._create_success_response(message="复盘流程完成")

        else:
            return self._create_success_response(message="响应已处理")

    def _execute_pre_start_tasks(self) -> Dict[str, Any]:
        """
        执行预启动任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Executing pre-start tasks")

            # 获取当前交易日
            current_date = TimeUtils.get_current_trade_date()
            self.task_state['current_date'] = current_date

            # 重置任务状态
            self.task_state.update({
                'data_collected': False,
                'stocks_selected': False,
                'pushed': False,
                'report_generated': False,
                'last_error': None
            })

            # 检查数据库连接
            try:
                db_manager.get_market_data(current_date)
                self.logger.info("Database connection verified")
            except Exception as e:
                self.logger.error(f"Database connection failed: {e}")
                return self._create_error_response(
                    error_code="DB_ERROR",
                    error_message="数据库连接失败"
                )

            # 检查推送截止时间是否合规
            if not TimeUtils.validate_push_time(self.push_deadline):
                self.logger.warning("Already past push deadline")

            return self._create_success_response(
                message="预启动任务完成",
                current_date=current_date
            )

        except Exception as e:
            self.logger.error(f"Error in pre-start tasks: {e}")
            return self._create_error_response(
                error_code="PRE_START_ERROR",
                error_message=str(e)
            )

    def _execute_data_collection(self) -> Dict[str, Any]:
        """
        执行数据采集任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting data collection")

            if not self.data_collector:
                return self._create_error_response(
                    error_code="AGENT_NOT_FOUND",
                    error_message="数据采集智能体未设置"
                )

            # 发送数据采集消息
            message = {
                'type': 'DATA_COLLECT_REQUEST',
                'trade_date': self.task_state.get('current_date'),
                'from_agent': self.name
            }

            response = self.data_collector.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error in data collection: {e}")
            return self._create_error_response(
                error_code="DATA_COLLECTION_ERROR",
                error_message=str(e)
            )

    def _execute_stock_selection(self) -> Dict[str, Any]:
        """
        执行选股任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting stock selection")

            if not self.stock_selector:
                return self._create_error_response(
                    error_code="AGENT_NOT_FOUND",
                    error_message="选股智能体未设置"
                )

            # 发送选股消息
            message = {
                'type': 'STOCK_SELECT_REQUEST',
                'trade_date': self.task_state.get('current_date'),
                'from_agent': self.name
            }

            response = self.stock_selector.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error in stock selection: {e}")
            return self._create_error_response(
                error_code="STOCK_SELECTION_ERROR",
                error_message=str(e)
            )

    def _execute_risk_control(self) -> Dict[str, Any]:
        """
        执行风控任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting risk control")

            if not self.risk_controller:
                return self._create_error_response(
                    error_code="AGENT_NOT_FOUND",
                    error_message="风控智能体未设置"
                )

            # 发送风控消息
            message = {
                'type': 'RISK_CONTROL_REQUEST',
                'trade_date': self.task_state.get('current_date'),
                'from_agent': self.name
            }

            response = self.risk_controller.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error in risk control: {e}")
            return self._create_error_response(
                error_code="RISK_CONTROL_ERROR",
                error_message=str(e)
            )

    def _execute_wechat_push(self) -> Dict[str, Any]:
        """
        执行微信推送任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting WeChat push")

            # 检查是否在推送截止时间之前
            if not TimeUtils.validate_push_time(self.push_deadline):
                self.logger.warning("Past push deadline, skipping push")
                return self._create_success_response(
                    message="已过推送截止时间，跳过推送",
                    action_taken="skipped"
                )

            if not self.wechat_pusher:
                return self._create_error_response(
                    error_code="AGENT_NOT_FOUND",
                    error_message="微信推送智能体未设置"
                )

            # 发送推送消息
            message = {
                'type': 'WECHAT_PUSH_REQUEST',
                'trade_date': self.task_state.get('current_date'),
                'from_agent': self.name,
                'is_final_push': True  # 标记为最终推送
            }

            response = self.wechat_pusher.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error in WeChat push: {e}")
            return self._create_error_response(
                error_code="WECHAT_PUSH_ERROR",
                error_message=str(e)
            )

    def _execute_report_generation(self) -> Dict[str, Any]:
        """
        执行复盘报告生成任务

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting report generation")

            if not self.reporter:
                return self._create_error_response(
                    error_code="AGENT_NOT_FOUND",
                    error_message="复盘智能体未设置"
                )

            # 发送复盘消息
            message = {
                'type': 'REPORT_REQUEST',
                'trade_date': self.task_state.get('current_date'),
                'from_agent': self.name
            }

            response = self.reporter.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error in report generation: {e}")
            return self._create_error_response(
                error_code="REPORT_GENERATION_ERROR",
                error_message=str(e)
            )

    def _execute_full_pipeline(self) -> Dict[str, Any]:
        """
        执行完整流程

        Returns:
            Dict: 处理结果
        """
        try:
            self.logger.info("Starting full pipeline")

            # 重置状态
            self._execute_pre_start_tasks()

            # 依次执行各阶段任务
            responses = []

            # 数据采集
            response = self._execute_data_collection()
            responses.append(('data_collection', response))

            if response.get('status') != 'success':
                return self._create_error_response(
                    error_code="PIPELINE_ERROR",
                    error_message="数据采集失败，终止流程"
                )

            # 选股
            response = self._execute_stock_selection()
            responses.append(('stock_selection', response))

            if response.get('status') != 'success':
                return self._create_error_response(
                    error_code="PIPELINE_ERROR",
                    error_message="选股失败，终止流程"
                )

            # 风控
            response = self._execute_risk_control()
            responses.append(('risk_control', response))

            if response.get('status') != 'success':
                return self._create_error_response(
                    error_code="PIPELINE_ERROR",
                    error_message="风控失败，终止流程"
                )

            # 微信推送
            response = self._execute_wechat_push()
            responses.append(('wechat_push', response))

            # 复盘
            response = self._execute_report_generation()
            responses.append(('report_generation', response))

            return self._create_success_response(
                message="完整流程执行完成",
                responses=responses
            )

        except Exception as e:
            self.logger.error(f"Error in full pipeline: {e}")
            return self._create_error_response(
                error_code="PIPELINE_ERROR",
                error_message=str(e)
            )
