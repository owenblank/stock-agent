# 尾盘3%-5%量化选股智能体系统

## 项目概述

基于AgentScope 1.0.19框架开发的完整量化选股智能体系统，实现自动化选股、风控、微信推送、复盘统计的全流程。

**核心目标**: 在交易日14:45:00前完成公众号推送，严格遵循SDD规范的十大选股步骤。

## 技术架构

### 技术栈
- **Python 3.11** + AgentScope 1.0.19 (多智能体框架)
- **SQLite 3.37+** (结构化数据) + **Parquet/pyarrow 16.1.0** (时序数据)
- **pandas 2.2.2** (数据处理) + **requests 2.32.3** (API调用)
- **APScheduler 3.10.4** (定时任务)

### 系统架构
```
CoordinatorAgent (协调者) → 14:29预启动 → 14:30数据采集 → 14:45选股推送 → 15:10复盘
    ↓
DataCollectorAgent → 板块排行/个股行情/K线/分时/公告数据 → SQLite+Parquet
    ↓
StockSelectAgent → SDD十大步骤筛选 → 涨幅→量比→换手率→市值→K线
    ↓
RiskControlAgent → 黑名单校验→仓位控制→止盈止损规则
    ↓
WechatPushAgent → 模板消息生成→access_token管理→API推送
    ↓
ReportAgent → 每日统计→胜率计算→周报生成→数据库存储
```

## 项目结构

```
stock-agent/
├── main.py                    # 程序入口，AgentScope初始化
├── config.yaml                # 全局配置，所有策略参数
├── pyproject.toml            # 项目配置和依赖管理
├── Dockerfile                 # Docker部署
├── .env.example               # 环境变量示例
├── CLAUDE.md                  # AI协作指南（本文件）
├── README.md                  # 项目文档
├── PROJECT_UPDATE_SUMMARY.md  # v2.0更新总结
├── agents/                    # 智能体目录
│   ├── base_agent.py          # 智能体基类
│   ├── coordinator_agent.py   # 协调者，Timer调度
│   ├── data_collector_agent.py # 数据采集
│   ├── stock_select_agent.py  # 选股策略核心
│   ├── risk_control_agent.py  # 风控
│   ├── wechat_push_agent.py   # 微信推送
│   └── report_agent.py        # 复盘统计
├── utils/                     # 工具类目录
│   ├── db_utils.py           # 数据库工具
│   ├── api_utils.py          # API工具
│   ├── all_a_stock_fetcher.py # 全量A股数据获取器（v2.0新增）
│   ├── daily_scheduler.py     # 定时任务调度器（v2.0新增）
│   ├── time_utils.py         # 时间工具
│   └── data_utils.py         # 数据工具
├── tests/                     # 测试目录
│   ├── run_tests.py          # 测试运行器
│   ├── unit/                 # 单元测试
│   └── integration/          # 集成测试
├── run_daily_screening.py    # 每日筛选脚本（v2.0新增）
├── test_all_stocks.py         # 全量A股测试脚本（v2.0新增）
├── test_system.py             # 系统测试脚本
├── real_data_tencent.py       # 真实数据获取（v2.0新增）
├── data/                      # 数据目录
│   ├── sqlite/               # SQLite数据库
│   └── parquet/              # Parquet时序数据
└── logs/                      # 日志目录
```

## SDD十大选股步骤

**前置条件**: 锁定当日涨幅前5板块，剔除冷门板块

1. **涨幅筛选** → 3%-5%（动态调整：牛市2%-6%，熊市2%-4%）
2. **量比筛选** → 1.5-3.0（量比>5.0直接剔除）
3. **换手率筛选** → 按市值分层（50-100亿:5%-12%, 100-200亿:3%-8%）
4. **流通市值筛选** → 50-200亿（牛市上限300亿，熊市下限80亿）
5. **持续放量验证** → 近3日台阶式放量，当日≥5日均量1.2倍
6. **K线形态筛选** → 5/10/20/60日均线多头排列
7. **买点判定** → 最佳/次佳买点（14:35-14:50执行）
8. **卖出规则** → 最多持有2日，止盈止损规则
9. **资金管理** → 单只≤10%，同时≤3只，单日亏损≤2%
10. **黑名单筛选** → ST/减持/业绩期/次新/涨跌停/诉讼

## 核心配置

### config.yaml 关键配置项

```yaml
# 策略参数
strategy:
  price_change:
    bull_market: [2.0, 6.0]  # 牛市涨幅区间
    bear_market: [2.0, 4.0]  # 熊市涨幅区间
    neutral_market: [3.0, 5.0]  # 震荡市涨幅区间

  volume_ratio:
    min: 1.5  # 最小量比
    max: 3.0  # 最大量比

  position:
    max_single: 0.1  # 单只股票最大仓位（10%）
    max_total: 3  # 最大持仓数量

# 系统配置
system:
  schedule:
    pre_start: "14:29:00"  # 预启动时间
    data_collect: "14:30:00"  # 数据采集时间
    push_deadline: "14:45:00"  # 推送截止时间
    report_time: "15:10:00"  # 复盘时间
```

### 环境变量配置

在 `.env` 文件中配置：

```bash
# 行情数据API配置（可选）
MARKET_API_KEY=your_api_key_here

# 微信公众号配置（可选）
WECHAT_APPID=your_appid_here
WECHAT_APPSECRET=your_appsecret_here
WECHAT_TEMPLATE_ID=your_template_id_here
WECHAT_OPENIDS=openid1,openid2,openid3
```

## 常用操作

### 系统测试
```bash
python test_system.py  # 运行所有模块测试
```

### 系统演示
```bash
python demo.py  # 运行系统演示
```

### 手动运行
```bash
python main.py run     # 手动触发完整流程
python main.py status  # 查看系统状态
python main.py test    # 测试微信推送
```

### Docker部署
```bash
docker build -t stock-quant-agent .
docker run -d \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  --env-file .env \
  stock-quant-agent
```

## 核心智能体说明

### CoordinatorAgent (协调者智能体)
- **职责**: 统一调度所有任务
- **关键方法**: `_execute_full_pipeline()`, `_execute_data_collection()`
- **配置**: `config.yaml` 中的 `system.schedule`

### DataCollectorAgent (数据采集智能体)
- **职责**: 采集板块排行、个股行情、K线、分时、公告数据
- **关键方法**: `_collect_sector_ranking()`, `_collect_stock_quotes()`
- **存储**: SQLite (结构化) + Parquet (时序)

### StockSelectAgent (选股策略智能体)
- **职责**: 严格执行SDD十大选股步骤
- **关键方法**: `_filter_by_price_change()`, `_filter_by_volume_ratio()`
- **核心**: 市场环境自动识别，动态切换参数

### RiskControlAgent (风控智能体)
- **职责**: 黑名单校验、仓位控制、止盈止损规则
- **关键方法**: `_assess_stock_risk()`, `_check_total_position_limit()`
- **规则**: 一票否决黑名单校验

### WechatPushAgent (微信推送智能体)
- **职责**: 生成标准模板消息并推送
- **关键方法**: `_generate_push_content()`, `_execute_push()`
- **截止**: 14:44:30终止重试

### ReportAgent (复盘智能体)
- **职责**: 每日统计、胜率计算、周报生成
- **关键方法**: `_generate_daily_report()`, `_calculate_win_rate()`
- **报告**: 存储到 `daily_reports` 表

## 数据库结构

### 核心表结构
- **market_data**: 当日市场行情数据
- **stock_pool**: 选股标的池
- **push_logs**: 推送日志
- **trade_records**: 模拟交易记录
- **blacklist**: 黑名单表
- **daily_reports**: 每日复盘报告
- **sector_data**: 板块数据表

### 数据清理策略
- SQLite数据保留90天
- Parquet数据保留30天
- 日志文件保留7天

## 开发指南

### 添加新智能体
1. 继承 `BaseAgent` 类
2. 实现 `_handle_message()` 方法
3. 在 `CoordinatorAgent` 中注册
4. 更新 `agents/__init__.py`

### 修改选股策略
1. 编辑 `config.yaml` 中的 `strategy` 部分
2. 在 `StockSelectAgent` 中实现新的筛选方法
3. 更新 `_handle_stock_select_request()` 流程

### 集成新数据源
1. 在 `api_utils.py` 中添加新的API客户端
2. 在 `DataCollectorAgent` 中调用新API
3. 更新配置文件添加新的API配置

## 调试技巧

### 查看日志
```bash
tail -f logs/stock_quant_agent.log  # 实时查看日志
```

### 检查数据库
```bash
sqlite3 data/sqlite/stock_quant.db
.tables
SELECT * FROM market_data ORDER BY rowid DESC LIMIT 10;
```

### 测试单个智能体
```python
from agents import StockSelectAgent
agent = StockSelectAgent(name="test", agent_config=config)
response = agent.reply({'type': 'STOCK_SELECT_REQUEST', 'trade_date': '2024-01-01'})
```

## 注意事项

1. **API配置**: 用户需要自行申请行情数据源API和微信公众号配置
2. **免责声明**: 所有推送内容必须包含标准免责声明
3. **数据安全**: 定期备份SQLite数据库和Parquet文件
4. **性能优化**: 数据采集使用多线程，避免阻塞主流程
5. **异常处理**: 所有外部调用都有重试机制和超时保护
6. **合规性**: 系统仅供学习研究，不构成投资建议

## 常见问题解决

### 问题1: 导入错误
```bash
# 确保使用正确的Python环境
"C:\Program Files\python\python.exe" test_system.py
```

### 问题2: 数据库锁定
```bash
# 关闭所有数据库连接，删除锁文件
rm data/sqlite/stock_quant.db-wal
```

### 问题3: 配置文件语法错误
```bash
# 验证YAML语法
python -c "import yaml; yaml.safe_load(open('config.yaml'))"
```

## 扩展方向

1. **数据源扩展**: 支持多个行情数据源，提高可靠性
2. **策略回测**: 增加历史数据回测功能
3. **Web界面**: 开发简单的Web管理界面
4. **多市场支持**: 扩展支持港股、美股等
5. **策略优化**: 支持用户自定义策略参数

## 系统状态

- ✅ 所有模块正常导入
- ✅ 数据库功能正常
- ✅ 时间工具正常工作
- ✅ 数据工具正常工作
- ✅ 所有智能体正常创建
- ✅ 系统已准备就绪

## AI协作建议

当在此项目中工作时，请注意：

1. **严格遵循SDD十大步骤**，不要简化或跳过任何步骤
2. **保持时间准确性**，所有操作必须在14:45前完成
3. **优先实现风控**，确保所有风险控制逻辑正常工作
4. **数据质量优先**，确保数据清洗和验证的准确性
5. **错误处理完善**，所有外部调用必须有异常处理
6. **日志记录详细**，便于问题排查和系统监控

---

**重要提醒**: 本系统为量化交易学习和研究工具，实际投资请谨慎决策，严格遵守相关法律法规。
