# DeepTrader v2.1

> 把聚宽策略直接搬到本地跑，不需要会员、不需要上传代码、完全私有。

---
## 功能特点

| 特点 | 说明 |
|------|------|
| **零门槛迁移** | 聚宽策略只需改 3 处就能跑 |
| **本地运行** | 数据存在本地，不需要每次联网 |
| **完全兼容** | 90%+ 聚宽 API 已支持 |
| **免费数据** | 支持 Tushare Pro / AkShare 双数据源 |
| **小白友好** | 提供自动迁移工具，一键转换 |
| **v2.1 新增** | @run_daily 装饰器、多股票下单、类名自动推导、16项 Bug 修复 |

---

## 快速开始

### 1. 安装依赖

```bash
pip install backtrader pandas numpy tushare python-dotenv akshare
```

### 2. 配置 Token 和数据源（必选）

**方式A — Tushare（需注册）**
1. 去 [tushare.pro](https://tushare.pro) 注册账号
2. 创建 `.env` 文件：

```
TUSHARE_TOKEN=你的token
JQ_DATA_SOURCES=tushare,akshare
```

**方式B — AkShare（无需注册）**
```ini
JQ_DATA_SOURCES=akshare
```

> 没有 Tushare token？直接用 AkShare 模式，配置 `JQ_DATA_SOURCES=akshare` 即可

### 3. 写一个策略

创建一个文件 `my_strategy.py`：

```python
# 聚宽策略（原始）
def initialize(context):
    context.stock = "000001.SZ"

def handle_data(context, data):
    order(context.stock, 100)
```

### 4. 一键迁移

```bash
python jq_trader/migrate.py my_strategy.py -o my_strategy_migrated.py -r
```

自动转换后生成（v2.1 起类名会从文件名自动推导）：

```python
from jq_trader import JQStrategy, Backtester

class MyStrategy(JQStrategy):
    def initialize(self, context):
        context.stock = "000001.SZ"

    def handle_data(self, context, data):
        self.order(context.stock, 100)

if __name__ == "__main__":
    bt = Backtester(
        strategy=MyStrategy,
        stock="000001.SZ",
        start_date="20200101",
        end_date="20231231",
        initial_cash=1000000,
    )
    bt.run()
```

### 5. 运行回测

```bash
python my_strategy_migrated.py
```

输出：

```
============================================================
  回测区间: 20200101 ~ 20231231
  股票代码: 000001.SZ
  初始资金: 1,000,000.00
  最终资金: 1,125,000.00
  净收益:   125,000.00
  收益率:   12.50%
============================================================
```

---

## 目录结构

```
DeepTrader/
├── jq_trader/              # 核心库（直接 import 使用）
│   ├── __init__.py
│   ├── env.py              # 策略基类 JQStrategy
│   ├── data.py             # 数据获取函数
│   ├── trade.py            # 交易函数
│   ├── objects.py           # 数据对象
│   ├── backtester.py       # 回测运行器
│   ├── adapter.py           # Backtrader 适配器
│   ├── utils.py            # 工具函数（含 .env 自动加载）
│   ├── migrate.py           # 聚宽策略 → jq_trader 迁移工具 ⭐
│   ├── reverse_migrate.py   # jq_trader → 聚宽策略 迁移工具 ⭐（新增）
│   └── docs/                # 文档
│
├── examples/               # 示例策略
│   └── demo.py
│
├── .env                    # Token 配置（不要提交到 GitHub）
├── .env.example            # Token 模板
└── .gitignore
```

---

## 核心 API

### 数据获取

```python
from jq_trader import data

# 获取历史行情
df = data.get_price("000001.SZ", count=100)

# 交易日列表
days = data.get_trade_days(start_date="20200101", end_date="20201231")

# 指数成分股
stocks = data.get_index_stocks("000300.XSHG")  # 沪深300

# 行业成分股
stocks = data.get_industry_stocks("银行")

# 概念成分股（开盘啦）
stocks = data.get_concept_stocks("AI低代码概念")
```

### 下单交易

```python
class MyStrategy(JQStrategy):
    def handle_data(self, context, data):
        # 市价单：买100股
        self.order("000001.SZ", 100)

        # 目标持仓：持有200股
        self.order_target("000001.SZ", 200)

        # 按金额：买入5000元
        self.order_value("000001.SZ", 5000)
```

### 定时任务

```python
from jq_trader.env import run_daily, run_weekly, run_monthly

class MyStrategy(JQStrategy):
    @run_daily(time_str="14:30")
    def rebalance(self, context):
        # 每天14:30执行
        pass

    @run_weekly(weekday=0, time_str="09:30")
    def weekly_review(self, context):
        # 每周一9:30执行
        pass
```

---

## 迁移工具

### 正向：聚宽策略 → jq_trader（本地运行）

把聚宽策略代码粘贴到文件，直接运行迁移工具：

```bash
# 基本迁移
python jq_trader/migrate.py 原始策略.py -o 迁移后策略.py

# 同时添加运行代码
python jq_trader/migrate.py 原始策略.py -o 迁移后策略.py -r
```

**会自动转换**：
- `def initialize(context):` → `class X(JQStrategy): def initialize(self, context):`
- `g.xxx` → `self.g.xxx`
- `context.portfolio.positions[stock]` → `self.get_position()`
- `attribute_history(...)` → `self.history(...)`
- 添加 `Backtester` 运行代码

### 反向：jq_trader 策略 → 聚宽（上传到聚宽平台）

```bash
python jq_trader/reverse_migrate.py 本地策略.py -o 聚宽策略.py
```

**会自动转换**：
- `class Xxx(JQStrategy):` → `class Xxx:`
- `self.g.xxx` → `g.xxx`
- `self.order(...)` → `order(...)`
- `self.sma(period)` → `mean(attribute_history(...))`
- `.SZ` → `.XSHE`、`.SH` → `.XSHG`

---

## 示例策略

### 双均线策略

```python
from jq_trader import JQStrategy, Backtester

class MaCrossStrategy(JQStrategy):
    def initialize(self, context):
        context.stock = "000001.SZ"
        self.g.short_ma = 5
        self.g.long_ma = 20

    def handle_data(self, context, data):
        closes = self.history(self.g.long_ma, fields="close")
        if len(closes) < self.g.long_ma:
            return

        ma5 = sum(closes[-self.g.short_ma:]) / self.g.short_ma
        ma20 = sum(closes[-self.g.long_ma:]) / self.g.long_ma

        pos = self.get_position()
        if ma5 > ma20 and pos["amount"] == 0:
            self.order(context.stock, 100)
        elif ma5 < ma20 and pos["amount"] > 0:
            self.order(context.stock, -pos["amount"])

bt = Backtester(
    strategy=MaCrossStrategy,
    stock="000001.SZ",
    start_date="20200101",
    end_date="20231231",
)
bt.run()
```

更多示例在 `examples/` 目录。

---

## v2.1 更新内容（2026-05-08）

| 类别 | 改进 |
|------|------|
| **@run_daily 装饰器** | 修复装饰器不生效问题，现在自动发现并注册每日/每周/每月任务 |
| **多股票下单** | `order`/`order_target`/`order_value` 等方法正确使用对应股票的 data feed |
| **类名推导** | `migrate.py` 自动从代码或文件名推导策略类名（不再硬编码 MaCrossStrategy） |
| **attribute_history** | 迁移时正确保留 `fields` 参数和变量 count |
| **回测回调** | `before_trading_start` / `after_trading_end` 现在会被实际调用 |
| **北交所支持** | `normalize_code` / `is_bj_code` 正确识别 8xxxxx 北交所代码 |
| **税/费** | `set_commission` 的 tax 参数现在实际生效 |
| **Bug 修复** | 共修复 16 个 Bug（详见 `jq_trader/修改日志.md`） |

---

## 已知限制

- **单股票/固定组合**：Backtester 当前设计为固定股票池回测，不支持动态选股多标的策略（如小市值轮动）
- **仅日线**：不支持分钟级数据（`unit='1m'` 等）
- **不支持 jqdata Query API**：`get_fundamentals(query(...))` 需手动改写
- **不支持聚宽特有对象**：`OrderCost`、`FixedSlippage`、`OrderStatus` 等需替换
- **`run_daily` 函数调用形式**：聚宽的 `run_daily(func, time)` 形式需手动改为 `@run_daily(time_str=time)` 装饰器

---

## 常见问题

**Q: 需要多少积分？**
A: Tushare 免费账号基础额度够日常使用。部分高级接口（如分笔数据）需要付费积分。

**Q: 本地需要存数据吗？**
A: 不需要。本地有 Parquet 数据时会优先使用，没有则自动用 Tushare API。

**Q: 本地数据缓存路径在哪？**
A: 有两个缓存位置：
- **策略变量缓存**（`.pkl`）：`jq_trader/cache/` 目录（自动创建）
- **股票K线数据**（`.parquet`）：默认 `D:\A股全数据260320\个股日线\`

**Q: 换了电脑怎么修改本地缓存路径？**
A: 两种方式：

**方式一：环境变量（推荐）**
```bash
# Windows PowerShell
$env:jq_DATA_DIR="D:\你的新路径\A股数据"

# 或在 .env 文件中添加
jq_DATA_DIR=D:\你的新路径\A股数据
```

**方式二：代码中设置**
```python
from jq_trader.utils import set_data_dir
set_data_dir("D:\\你的新路径\\A股数据")
```

数据目录结构应为：`{数据根目录}/个股日线/*.parquet`，文件名格式：`{股票代码}_{开始日期}_{结束日期}.parquet`

**Q: 策略保密吗？**
A: 完全本地运行，代码不外传。

**Q: 支持实时交易吗？**
A: 目前仅支持回测。实时交易是第三阶段计划。

**Q: 迁移失败怎么办？**
A: 部分复杂聚宽策略（使用 jqdata Query、分钟数据等）需要手动改造。参考 [已知限制](#已知限制) 和 `测试/` 目录中的案例。

---

## 文档

详细文档在 `jq_trader/docs/` 目录：

| 文档 | 内容 |
|------|------|
| [USER_GUIDE.md](./jq_trader/docs/USER_GUIDE.md) | 快速入门 |
| [MIGRATION_GUIDE.md](./jq_trader/docs/MIGRATION_GUIDE.md) | 迁移指南 |
| [MIGRATION_EXAMPLE.md](./jq_trader/docs/MIGRATION_EXAMPLE.md) | 并排对比示例 |
| [API_REFERENCE.md](./jq_trader/docs/API_REFERENCE.md) | API 对照表 |
| [ARCHITECTURE.md](./jq_trader/docs/ARCHITECTURE.md) | 架构设计 |
| [MIGRATION_STATUS.md](./jq_trader/docs/MIGRATION_STATUS.md) | 开发进度 |

---

## 许可

MIT License
