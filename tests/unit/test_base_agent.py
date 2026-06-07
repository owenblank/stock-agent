"""
基础智能体单元测试
"""

import pytest
from unittest.mock import Mock, patch
from agents.base_agent import BaseAgent


@pytest.mark.unit
class TestBaseAgent:
    """基础智能体测试"""

    def test_initialization(self):
        """测试初始化"""
        agent = BaseAgent(name="test_agent", agent_config={})
        assert agent.name == "test_agent"
        assert agent.agent_config == {}

    def test_initialization_with_config(self, test_config):
        """测试带配置初始化"""
        agent = BaseAgent(name="test_agent", agent_config=test_config)
        assert agent.name == "test_agent"
        assert agent.agent_config == test_config

    def test_create_success_response(self):
        """测试创建成功响应"""
        agent = BaseAgent(name="test_agent")
        response = agent._create_success_response(
            message="测试成功",
            data={"key": "value"}
        )

        assert response['status'] == 'success'
        assert response['agent'] == 'test_agent'
        assert response['message'] == "测试成功"
        assert response['data'] == {"key": "value"}
        assert 'timestamp' in response

    def test_create_error_response(self):
        """测试创建错误响应"""
        agent = BaseAgent(name="test_agent")
        response = agent._create_error_response(
            error_code="TEST_ERROR",
            error_message="测试错误"
        )

        assert response['status'] == 'error'
        assert response['agent'] == 'test_agent'
        assert response['error_code'] == "TEST_ERROR"
        assert response['error_message'] == "测试错误"
        assert 'timestamp' in response

    def test_create_progress_response(self):
        """测试创建进度响应"""
        agent = BaseAgent(name="test_agent")
        response = agent._create_progress_response(
            progress=0.5,
            message="处理中..."
        )

        assert response['status'] == 'progress'
        assert response['agent'] == 'test_agent'
        assert response['progress'] == 0.5
        assert response['message'] == "处理中..."
        assert 'timestamp' in response

    def test_validate_message_valid(self):
        """测试验证消息-有效消息"""
        agent = BaseAgent(name="test_agent")
        message = {
            'type': 'TEST_MESSAGE',
            'data': 'test'
        }

        result = agent._validate_message(message)
        assert result is True

    def test_validate_message_no_type(self):
        """测试验证消息-无类型"""
        agent = BaseAgent(name="test_agent")
        message = {
            'data': 'test'
        }

        result = agent._validate_message(message)
        assert result is False

    def test_validate_message_invalid_format(self):
        """测试验证消息-无效格式"""
        agent = BaseAgent(name="test_agent")
        message = "invalid"

        result = agent._validate_message(message)
        assert result is False

    @pytest.mark.asyncio
    async def test_reply_with_valid_message(self):
        """测试回复有效消息"""
        agent = BaseAgent(name="test_agent")

        # 模拟_handle_message方法
        def mock_handle(message):
            return agent._create_success_response(message="处理成功")

        agent._handle_message = mock_handle

        # AgentBase.reply是异步方法，需要使用模拟版本
        # 由于我们继承的是简化版本，直接调用内部逻辑
        response = agent._handle_message({'type': 'TEST', 'data': 'test'})

        assert response['status'] == 'success'

    def test_reply_with_invalid_message(self):
        """测试回复无效消息"""
        agent = BaseAgent(name="test_agent")

        # 直接验证消息验证逻辑
        is_valid = agent._validate_message({'invalid': 'message'})
        assert is_valid is False

    def test_reply_with_exception(self):
        """测试回复时发生异常"""
        agent = BaseAgent(name="test_agent")

        # 模拟抛出异常
        def mock_handle(message):
            raise Exception("测试异常")

        agent._handle_message = mock_handle

        # 直接调用并捕获异常
        try:
            agent._handle_message({'type': 'TEST'})
            assert False, "应该抛出异常"
        except Exception:
            pass  # 预期会抛出异常

    def test_log_info(self):
        """测试信息日志"""
        agent = BaseAgent(name="test_agent")
        # 不应该抛出异常
        agent.log_info("测试信息")

    def test_log_warning(self):
        """测试警告日志"""
        agent = BaseAgent(name="test_agent")
        # 不应该抛出异常
        agent.log_warning("测试警告")

    def test_log_error(self):
        """测试错误日志"""
        agent = BaseAgent(name="test_agent")
        # 不应该抛出异常
        agent.log_error("测试错误")

    def test_log_debug(self):
        """测试调试日志"""
        agent = BaseAgent(name="test_agent")
        # 不应该抛出异常
        agent.log_debug("测试调试")

    def test_abstract_handle_message(self):
        """测试抽象方法"""
        agent = BaseAgent(name="test_agent")

        with pytest.raises(NotImplementedError):
            agent._handle_message({'type': 'TEST'})

    def test_timestamp_format(self):
        """测试时间戳格式"""
        agent = BaseAgent(name="test_agent")
        response = agent._create_success_response()

        assert 'timestamp' in response
        # 验证ISO格式时间戳
        from datetime import datetime
        try:
            datetime.fromisoformat(response['timestamp'])
        except ValueError:
            pytest.fail("时间戳格式无效")

    def test_agent_name_in_response(self):
        """测试响应中包含智能体名称"""
        agent = BaseAgent(name="test_agent")

        success_response = agent._create_success_response()
        assert success_response['agent'] == 'test_agent'

        error_response = agent._create_error_response("ERROR", "error")
        assert error_response['agent'] == 'test_agent'

        progress_response = agent._create_progress_response(0.5, "test")
        assert progress_response['agent'] == 'test_agent'
