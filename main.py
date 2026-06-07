"""
尾盘3%-5%量化选股智能体系统
基于AgentScope 1.0.19框架的完整量化选股系统
"""

import os
import sys
import yaml
import logging
import signal
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# 添加项目路径到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入智能体
from agents import (
    CoordinatorAgent,
    DataCollectorAgent,
    StockSelectAgent,
    RiskControlAgent,
    WechatPushAgent,
    ReportAgent
)

# 导入工具类
from utils import db_manager, time_utils


class StockQuantSystem:
    """量化选股系统主类"""

    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化系统

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = {}
        self.agents = {}
        self.running = False

        # 设置日志
        self._setup_logging()

        # 加载配置
        self._load_config()

        # 初始化数据库
        self._init_database()

        # 初始化智能体
        self._init_agents()

        # 设置信号处理
        self._setup_signal_handlers()

        self.logger.info("Stock Quant System initialized")

    def _setup_logging(self):
        """设置日志"""
        # 创建logs目录
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)

        # 配置日志
        log_level = os.getenv('LOG_LEVEL', 'INFO')

        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_dir / 'stock_quant_agent.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    def _load_config(self):
        """加载配置文件"""
        try:
            # 加载环境变量
            load_dotenv()

            # 读取配置文件
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)

            # 替换环境变量
            self._replace_env_variables(self.config)

            self.logger.info(f"Configuration loaded from {self.config_path}")

        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            raise

    def _replace_env_variables(self, config):
        """
        递归替换配置中的环境变量

        Args:
            config: 配置字典
        """
        if isinstance(config, dict):
            for key, value in config.items():
                if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
                    env_var = value[2:-1]
                    config[key] = os.getenv(env_var, value)
                elif isinstance(value, (dict, list)):
                    self._replace_env_variables(value)
        elif isinstance(config, list):
            for item in config:
                self._replace_env_variables(item)

    def _init_database(self):
        """初始化数据库"""
        try:
            # 数据库在db_utils初始化时自动创建
            test_connection = db_manager.get_connection()
            self.logger.info("Database initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise

    def _init_agents(self):
        """初始化智能体"""
        try:
            # 创建智能体实例
            coordinator = CoordinatorAgent(
                name="coordinator",
                agent_config=self.config
            )

            data_collector = DataCollectorAgent(
                name="data_collector",
                agent_config=self.config
            )

            stock_selector = StockSelectAgent(
                name="stock_selector",
                agent_config=self.config
            )

            risk_controller = RiskControlAgent(
                name="risk_controller",
                agent_config=self.config
            )

            wechat_pusher = WechatPushAgent(
                name="wechat_pusher",
                agent_config=self.config
            )

            reporter = ReportAgent(
                name="reporter",
                agent_config=self.config
            )

            # 设置智能体引用关系
            coordinator.set_agents(
                data_collector=data_collector,
                stock_selector=stock_selector,
                risk_controller=risk_controller,
                wechat_pusher=wechat_pusher,
                reporter=reporter
            )

            # 保存智能体引用
            self.agents = {
                'coordinator': coordinator,
                'data_collector': data_collector,
                'stock_selector': stock_selector,
                'risk_controller': risk_controller,
                'wechat_pusher': wechat_pusher,
                'reporter': reporter
            }

            self.logger.info("All agents initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize agents: {e}")
            raise

    def _setup_signal_handlers(self):
        """设置信号处理器"""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """
        信号处理器

        Args:
            signum: 信号编号
            frame: 当前栈帧
        """
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown()

    def start(self):
        """启动系统"""
        try:
            self.running = True
            self.logger.info("Stock Quant System starting...")

            # 模拟定时任务调度
            # 在实际部署中，应该使用AgentScope的Timer组件
            self._run_simulation()

        except Exception as e:
            self.logger.error(f"Error starting system: {e}")
            self.shutdown()

    def _run_simulation(self):
        """
        运行模拟流程
        用于测试和演示
        """
        try:
            coordinator = self.agents['coordinator']

            # 执行完整流程
            self.logger.info("Starting full pipeline simulation...")

            # 1. 预启动
            pre_start_msg = {
                'type': 'TIMER_TRIGGER',
                'trigger_time': self.config.get('system', {}).get('schedule', {}).get('pre_start', '14:29:00'),
                'timestamp': datetime.now().isoformat()
            }
            response = coordinator.reply(pre_start_msg)
            self.logger.info(f"Pre-start response: {response.get('status')}")

            # 2. 数据采集
            data_collect_msg = {
                'type': 'DATA_COLLECT_REQUEST',
                'trade_date': time_utils.get_current_trade_date(),
                'timestamp': datetime.now().isoformat()
            }
            response = coordinator.reply(data_collect_msg)
            self.logger.info(f"Data collection response: {response.get('status')}")

            # 3. 选股
            if response.get('status') == 'success':
                stock_select_msg = {
                    'type': 'STOCK_SELECT_REQUEST',
                    'trade_date': time_utils.get_current_trade_date(),
                    'timestamp': datetime.now().isoformat()
                }
                response = coordinator.reply(stock_select_msg)
                self.logger.info(f"Stock selection response: {response.get('status')}")

            # 4. 风控
            if response.get('status') == 'success':
                risk_control_msg = {
                    'type': 'RISK_CONTROL_REQUEST',
                    'trade_date': time_utils.get_current_trade_date(),
                    'selected_stocks': response.get('selected_stocks', []),
                    'timestamp': datetime.now().isoformat()
                }
                response = coordinator.reply(risk_control_msg)
                self.logger.info(f"Risk control response: {response.get('status')}")

            # 5. 微信推送
            if response.get('status') == 'success':
                wechat_push_msg = {
                    'type': 'WECHAT_PUSH_REQUEST',
                    'trade_date': time_utils.get_current_trade_date(),
                    'final_stocks': response.get('final_stocks', []),
                    'timestamp': datetime.now().isoformat()
                }
                response = coordinator.reply(wechat_push_msg)
                self.logger.info(f"WeChat push response: {response.get('status')}")

            # 6. 复盘
            report_msg = {
                'type': 'REPORT_REQUEST',
                'trade_date': time_utils.get_current_trade_date(),
                'timestamp': datetime.now().isoformat()
            }
            response = coordinator.reply(report_msg)
            self.logger.info(f"Report response: {response.get('status')}")

            self.logger.info("Pipeline simulation completed")

        except Exception as e:
            self.logger.error(f"Error in simulation: {e}")
            raise

    def shutdown(self):
        """关闭系统"""
        if not self.running:
            return

        self.running = False
        self.logger.info("Stock Quant System shutting down...")

        # 清理资源
        try:
            # 执行数据清理
            sqlite_days = self.config.get('system', {}).get('data_retention', {}).get('sqlite_days', 90)
            db_manager.cleanup_old_data(sqlite_days=sqlite_days)

            self.logger.info("System shutdown completed")

        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")

    def run_manual_trigger(self, task: str):
        """
        手动触发任务

        Args:
            task: 任务名称
        """
        try:
            coordinator = self.agents['coordinator']

            message = {
                'type': 'MANUAL_TRIGGER',
                'task': task,
                'timestamp': datetime.now().isoformat()
            }

            response = coordinator.reply(message)

            self.logger.info(f"Manual trigger '{task}' completed: {response.get('status')}")
            return response

        except Exception as e:
            self.logger.error(f"Error in manual trigger: {e}")
            return None

    def get_status(self):
        """获取系统状态"""
        try:
            coordinator = self.agents['coordinator']

            message = {
                'type': 'STATUS_QUERY',
                'timestamp': datetime.now().isoformat()
            }

            response = coordinator.reply(message)
            return response

        except Exception as e:
            self.logger.error(f"Error getting status: {e}")
            return None


def main():
    """主函数"""
    print("=== 尾盘3%-5%量化选股智能体系统 ===")
    print("基于 AgentScope 1.0.19 框架")
    print("")

    try:
        # 创建系统实例
        system = StockQuantSystem()

        # 检查命令行参数
        if len(sys.argv) > 1:
            command = sys.argv[1]

            if command == 'status':
                # 查询状态
                status = system.get_status()
                print(f"系统状态: {status}")

            elif command == 'run':
                # 手动运行完整流程
                print("手动触发完整流程...")
                response = system.run_manual_trigger('full_pipeline')
                print(f"执行结果: {response}")

            elif command == 'test':
                # 测试微信推送
                print("测试微信推送...")
                wechat_agent = system.agents['wechat_pusher']
                success = wechat_agent.test_push("系统测试消息")
                print(f"测试结果: {'成功' if success else '失败'}")

            else:
                print(f"未知命令: {command}")
                print("可用命令: status, run, test")

        else:
            # 正常启动系统
            system.start()

    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序异常退出: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
