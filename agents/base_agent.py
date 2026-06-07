"""
智能体基类
所有智能体的基础类，提供统一的消息处理和错误管理
"""

from agentscope.agent import AgentBase
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import traceback

logger = logging.getLogger(__name__)


class BaseAgent(AgentBase):
    """智能体基类"""

    def __init__(self, name: str, agent_config: Optional[Dict[str, Any]] = None):
        """
        初始化智能体基类

        Args:
            name: 智能体名称
            agent_config: 智能体配置
        """
        super().__init__()
        self.name = name
        self.agent_config = agent_config or {}
        self.logger = logging.getLogger(f"agent.{name}")

    def reply(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        统一的消息回复方法

        Args:
            message: 接收到的消息

        Returns:
            Dict: 回复消息
        """
        try:
            self.logger.info(f"Received message: {message.get('type', 'unknown')}")

            # 验证消息格式
            if not self._validate_message(message):
                return self._create_error_response(
                    error_code="INVALID_MESSAGE",
                    error_message="消息格式无效"
                )

            # 处理消息
            response = self._handle_message(message)

            # 添加时间戳
            if response:
                response['timestamp'] = datetime.now().isoformat()

            return response

        except Exception as e:
            error_msg = f"Error in {self.name}: {str(e)}"
            self.logger.error(error_msg)
            self.logger.error(traceback.format_exc())

            return self._create_error_response(
                error_code="PROCESSING_ERROR",
                error_message=error_msg
            )

    def _validate_message(self, message: Dict[str, Any]) -> bool:
        """
        验证消息格式

        Args:
            message: 待验证的消息

        Returns:
            bool: 是否有效
        """
        if not isinstance(message, dict):
            return False

        if 'type' not in message:
            return False

        return True

    def _handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理消息的抽象方法，子类必须实现

        Args:
            message: 接收到的消息

        Returns:
            Dict: 处理结果
        """
        raise NotImplementedError("Subclasses must implement _handle_message")

    def _create_success_response(self, **kwargs) -> Dict[str, Any]:
        """
        创建成功响应

        Args:
            **kwargs: 响应数据

        Returns:
            Dict: 成功响应
        """
        response = {
            'status': 'success',
            'agent': self.name,
            'timestamp': datetime.now().isoformat()
        }
        response.update(kwargs)
        return response

    def _create_error_response(self, error_code: str, error_message: str,
                              **kwargs) -> Dict[str, Any]:
        """
        创建错误响应

        Args:
            error_code: 错误代码
            error_message: 错误消息
            **kwargs: 其他响应数据

        Returns:
            Dict: 错误响应
        """
        response = {
            'status': 'error',
            'agent': self.name,
            'error_code': error_code,
            'error_message': error_message,
            'timestamp': datetime.now().isoformat()
        }
        response.update(kwargs)
        return response

    def _create_progress_response(self, progress: float, message: str,
                                 **kwargs) -> Dict[str, Any]:
        """
        创建进度响应

        Args:
            progress: 进度（0-1）
            message: 进度消息
            **kwargs: 其他响应数据

        Returns:
            Dict: 进度响应
        """
        response = {
            'status': 'progress',
            'agent': self.name,
            'progress': progress,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }
        response.update(kwargs)
        return response

    def log_info(self, message: str):
        """记录信息日志"""
        self.logger.info(message)

    def log_warning(self, message: str):
        """记录警告日志"""
        self.logger.warning(message)

    def log_error(self, message: str):
        """记录错误日志"""
        self.logger.error(message)

    def log_debug(self, message: str):
        """记录调试日志"""
        self.logger.debug(message)
