# 测试文档

## 测试概述

本目录包含尾盘3%-5%量化选股智能体系统的所有单元测试和集成测试。

## 测试结构

```
tests/
├── __init__.py              # 测试模块初始化
├── conftest.py              # pytest配置和测试固件
├── run_tests.py             # 测试运行脚本
├── README.md                # 本文件
├── unit/                    # 单元测试
│   ├── test_db_utils.py    # 数据库工具测试
│   ├── test_api_utils.py   # API工具测试
│   ├── test_time_utils.py  # 时间工具测试
│   ├── test_data_utils.py  # 数据工具测试
│   ├── test_base_agent.py  # 基础智能体测试
│   └── test_coordinator_agent.py  # 协调者智能体测试
└── integration/             # 集成测试（待添加）
```

## 测试类型

### 单元测试 (Unit Tests)
- 测试单个函数和类的方法
- 使用模拟对象隔离依赖
- 快速执行，易于调试

### 集成测试 (Integration Tests)
- 测试模块之间的交互
- 测试完整的数据流程
- 验证系统集成

## 运行测试

### 安装测试依赖
```bash
pip install pytest pytest-cov pytest-mock
```

### 运行所有测试
```bash
# 方法1: 使用pytest
pytest tests/ -v

# 方法2: 使用测试脚本
python tests/run_tests.py all
```

### 运行单元测试
```bash
# 使用pytest
pytest tests/unit/ -v -m unit

# 使用测试脚本
python tests/run_tests.py unit
```

### 运行集成测试
```bash
# 使用pytest
pytest tests/integration/ -v -m integration

# 使用测试脚本
python tests/run_tests.py integration
```

### 生成覆盖率报告
```bash
# 使用pytest
pytest tests/ --cov=agents --cov=utils --cov-report=html

# 使用测试脚本
python tests/run_tests.py coverage
```

## 测试固件 (Fixtures)

### conftest.py 提供的固件

- `temp_dir`: 临时目录
- `test_config`: 测试配置
- `sample_market_data`: 样本市场数据
- `sample_sector_data`: 样本板块数据
- `sample_kline_data`: 样本K线数据
- `mock_db`: 模拟数据库

## 测试标记

使用pytest标记来分类测试：

```bash
# 只运行单元测试
pytest -m unit

# 只运行集成测试
pytest -m integration

# 只运行慢速测试
pytest -m slow

# 排除慢速测试
pytest -m "not slow"
```

## 测试覆盖范围

### 工具类测试 (tests/unit/)
- ✅ `test_db_utils.py` - 数据库管理、CRUD操作
- ✅ `test_api_utils.py` - API调用、错误处理
- ✅ `test_time_utils.py` - 交易日判断、时间计算
- ✅ `test_data_utils.py` - 数据处理、技术指标

### 智能体测试 (tests/unit/)
- ✅ `test_base_agent.py` - 基础智能体功能
- ✅ `test_coordinator_agent.py` - 协调者智能体
- 🔄 `test_data_collector_agent.py` - 数据采集智能体（待添加）
- 🔄 `test_stock_select_agent.py` - 选股智能体（待添加）
- 🔄 `test_risk_control_agent.py` - 风控智能体（待添加）
- 🔄 `test_wechat_push_agent.py` - 微信推送智能体（待添加）
- 🔄 `test_report_agent.py` - 复盘智能体（待添加）

## 编写新测试

### 1. 单元测试模板

```python
import pytest
from unittest.mock import Mock, patch
from your_module import YourClass

@pytest.mark.unit
class TestYourClass:
    """YourClass测试"""

    def test_initialization(self, test_config):
        """测试初始化"""
        obj = YourClass(config=test_config)
        assert obj is not None

    def test_method_with_valid_input(self):
        """测试方法-有效输入"""
        obj = YourClass()
        result = obj.method('valid_input')
        assert result is not None

    def test_method_with_invalid_input(self):
        """测试方法-无效输入"""
        obj = YourClass()
        with pytest.raises(ValueError):
            obj.method('invalid_input')
```

### 2. 集成测试模板

```python
import pytest
from your_module import YourClass

@pytest.mark.integration
class TestIntegration:
    """集成测试"""

    def test_full_pipeline(self):
        """测试完整流程"""
        # 设置测试环境
        # 执行测试
        # 验证结果
        # 清理环境
        pass
```

## 测试最佳实践

### 1. 命名规范
- 测试文件: `test_<module_name>.py`
- 测试类: `Test<ClassName>`
- 测试方法: `test_<method_name>_<scenario>`

### 2. 测试结构
每个测试应该遵循AAA模式：
- **Arrange** (准备): 设置测试环境和数据
- **Act** (执行): 调用被测试的方法
- **Assert** (断言): 验证结果

### 3. 测试隔离
- 每个测试应该独立运行
- 使用临时目录和模拟对象
- 避免测试之间的依赖关系

### 4. 错误测试
不仅要测试正常情况，还要测试：
- 边界条件
- 异常输入
- 错误处理
- 资源限制

## 持续集成

测试应该在以下时机运行：
- 代码提交前
- 每次构建时
- 合并到主分支前

## 常见问题

### Q: 测试运行缓慢怎么办？
A:
1. 使用标记将慢速测试分开：`@pytest.mark.slow`
2. 在开发时跳过慢速测试：`pytest -m "not slow"`
3. 使用并行测试：`pytest-xdist`

### Q: 如何调试失败的测试？
A:
1. 使用 `-v` 标志显示详细信息：`pytest -v`
2. 使用 `-s` 标志显示输出：`pytest -s`
3. 只运行失败的测试：`pytest --lf`
4. 使用pdb调试：`pytest --pdb`

### Q: 如何模拟外部依赖？
A:
1. 使用 `unittest.mock.Mock` 创建模拟对象
2. 使用 `unittest.mock.patch` 模拟函数和类
3. 使用测试固件提供模拟数据

## 测试覆盖率目标

- **单元测试覆盖率**: > 80%
- **关键路径覆盖率**: 100%
- **整体代码覆盖率**: > 70%

## 扩展测试计划

### 待添加测试
- [ ] 完整的智能体单元测试
- [ ] 集成测试套件
- [ ] 性能测试
- [ ] 端到端测试
- [ ] API模拟服务器测试

### 测试改进计划
1. 添加更多边界条件测试
2. 增加异常情况测试
3. 实现性能基准测试
4. 添加压力测试
5. 实现测试数据生成器

## 贡献指南

添加新测试时请遵循：
1. 保持测试简单明了
2. 遵循现有的命名规范
3. 添加必要的文档字符串
4. 确保测试独立运行
5. 更新本README文档

---

**注意**: 本测试系统使用pytest框架，确保在运行测试前已安装所有依赖。
