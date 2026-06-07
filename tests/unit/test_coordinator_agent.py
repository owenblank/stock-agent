"""
协调者智能体单元测试
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from agents.coordinator_agent import CoordinatorAgent


@pytest.mark.unit
class TestCoordinatorAgent:
    """协调者智能体测试"""

    def test_initialization(self, test_config):
        """测试初始化"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)
        assert agent.name == "coordinator"
        assert agent.pre_start_time == "14:29:00"
        assert agent.data_collect_time == "14:30:00"
        assert agent.push_deadline == "14:45:00"
        assert agent.report_time == "15:10:00"

    def test_initialization_with_default_config(self):
        """测试使用默认配置初始化"""
        agent = CoordinatorAgent(name="coordinator")
        # 应该有默认值
        assert hasattr(agent, 'pre_start_time')

    def test_set_agents(self, test_config):
        """测试设置智能体引用"""
        coordinator = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 创建模拟智能体
        mock_agents = {
            'data_collector': Mock(),
            'stock_selector': Mock(),
            'risk_controller': Mock(),
            'wechat_pusher': Mock(),
            'reporter': Mock()
        }

        coordinator.set_agents(**mock_agents)

        # 验证引用已设置
        assert coordinator.data_collector is not None
        assert coordinator.stock_selector is not None
        assert coordinator.risk_controller is not None
        assert coordinator.wechat_pusher is not None
        assert coordinator.reporter is not None

    def test_handle_timer_trigger_pre_start(self, test_config):
        """测试处理定时器触发-预启动"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'TIMER_TRIGGER',
            'trigger_time': "14:29:00"
        }

        response = agent._handle_timer_trigger(message)

        assert response['status'] in ['success', 'error']

    def test_handle_status_query(self, test_config):
        """测试处理状态查询"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'STATUS_QUERY'
        }

        response = agent._handle_status_query(message)

        assert response['status'] == 'success'
        assert 'task_state' in response

    def test_handle_manual_trigger(self, test_config):
        """测试处理手动触发"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'MANUAL_TRIGGER',
            'task': 'data_collection'
        }

        response = agent._handle_manual_trigger(message)

        assert response['status'] in ['success', 'error']

    def test_handle_unknown_message_type(self, test_config):
        """测试处理未知消息类型"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'UNKNOWN_TYPE'
        }

        response = agent._handle_message(message)

        assert response['status'] == 'error'
        assert 'UNKNOWN_MESSAGE_TYPE' in response['error_code']

    def test_execute_pre_start_tasks(self, test_config):
        """测试执行预启动任务"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        response = agent._execute_pre_start_tasks()

        assert response['status'] in ['success', 'error']
        if response['status'] == 'success':
            assert 'current_date' in response

    def test_execute_data_collection_without_agents(self, test_config):
        """测试执行数据采集-无智能体"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        response = agent._execute_data_collection()

        assert response['status'] == 'error'
        assert 'AGENT_NOT_FOUND' in response['error_code']

    def test_execute_stock_selection_without_agents(self, test_config):
        """测试执行选股-无智能体"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        response = agent._execute_stock_selection()

        assert response['status'] == 'error'
        assert 'AGENT_NOT_FOUND' in response['error_code']

    def test_task_state_initialization(self, test_config):
        """测试任务状态初始化"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 检查初始状态
        assert 'current_date' in agent.task_state
        assert 'data_collected' in agent.task_state
        assert 'stocks_selected' in agent.task_state
        assert 'pushed' in agent.task_state
        assert 'report_generated' in agent.task_state
        assert 'last_error' in agent.task_state

    def test_task_state_update(self, test_config):
        """测试任务状态更新"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 执行预启动任务应该更新状态
        initial_date = agent.task_state.get('current_date')

        agent._execute_pre_start_tasks()

        # 状态应该已更新
        assert agent.task_state['current_date'] is not None

    def test_handle_agent_response_success(self, test_config):
        """测试处理智能体响应-成功"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'AGENT_RESPONSE',
            'from_agent': 'data_collector',
            'status': 'success'
        }

        response = agent._handle_agent_response(message)

        # 应该返回成功响应或处理结果
        assert response is not None

    def test_handle_agent_response_failure(self, test_config):
        """测试处理智能体响应-失败"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'AGENT_RESPONSE',
            'from_agent': 'wechat_pusher',
            'status': 'error',
            'error_message': '推送失败'
        }

        response = agent._handle_agent_response(message)

        assert response is not None

    def test_schedule_times_configuration(self, test_config):
        """测试定时任务时间配置"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 验证时间配置正确加载
        schedule_config = test_config.get('system', {}).get('schedule', {})
        assert agent.pre_start_time == schedule_config.get('pre_start')
        assert agent.data_collect_time == schedule_config.get('data_collect')
        assert agent.push_deadline == schedule_config.get('push_deadline')
        assert agent.report_time == schedule_config.get('report_time')

    def test_push_configuration(self, test_config):
        """测试推送配置"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        push_config = test_config.get('wechat', {}).get('push', {})
        assert agent.push_retry_times == push_config.get('retry_times')
        assert agent.final_retry_time == push_config.get('final_retry_time')

    def test_reset_task_state(self, test_config):
        """测试重置任务状态"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 设置一些状态
        agent.task_state['data_collected'] = True
        agent.task_state['stocks_selected'] = True

        # 重置状态
        agent._execute_pre_start_tasks()

        # 状态应该被重置为False
        assert agent.task_state['data_collected'] is False
        assert agent.task_state['stocks_selected'] is False

    @patch('agents.coordinator_agent.TimeUtils.is_trading_day')
    def test_trading_day_check(self, mock_is_trading, test_config):
        """测试交易日检查"""
        # 模拟非交易日
        mock_is_trading.return_value = False

        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        message = {
            'type': 'TIMER_TRIGGER',
            'trigger_time': "14:29:00"
        }

        response = agent._handle_timer_trigger(message)

        # 非交易日应该跳过任务
        assert response.get('action_taken') == 'skipped'

    def test_error_handling_in_pipeline(self, test_config):
        """测试流程中的错误处理"""
        agent = CoordinatorAgent(name="coordinator", agent_config=test_config)

        # 设置模拟智能体，让其中一个失败
        mock_data_collector = Mock()
        mock_data_collector.reply = Mock(return_value={
            'status': 'error',
            'error_message': '数据采集失败'
        })

        agent.set_agents(
            data_collector=mock_data_collector,
            stock_selector=Mock(),
            risk_controller=Mock(),
            wechat_pusher=Mock(),
            reporter=Mock()
        )

        response = agent._execute_data_collection()

        # 应该返回错误响应
        assert response['status'] == 'error'

    def test_coordinator_name(self, test_config):
        """测试协调者名称"""
        agent = CoordinatorAgent(name="test_coordinator", agent_config=test_config)
        assert agent.name == "test_coordinator"
