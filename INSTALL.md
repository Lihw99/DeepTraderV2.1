# 安装与配置

## 系统要求

- Python 3.8+
- Windows / Linux / Mac

## 安装依赖

```bash
pip install backtrader pandas numpy tushare python-dotenv akshare
```

## 获取 Tushare Token（可选）

1. 访问 [tushare.pro](https://tushare.pro)
2. 注册账号（免费）
3. 登录后进入「个人中心」→「API TOKEN」
4. 复制 Token

## 配置 Token 和数据源

在 `DeepTraderV2` 目录下创建 `.env` 文件（可参考 `.env.example`）：

```bash
# 复制模板
cp .env.example .env
# 然后编辑 .env 填入你的 token
```

`.env` 文件内容：

```ini
TUSHARE_TOKEN=你的token
# 数据源配置：tushare,akshare 表示先Tushare，失败则AkShare
# 也可单独使用 akshare（无需token）
JQ_DATA_SOURCES=tushare,akshare
```

> **重要**：`TUSHARE_TOKEN=` 后面不要加引号，直接写 token

## 验证安装

```bash
cd DeepTraderV2
python -c "from jq_trader import data; print('OK:', len(data.get_trade_days(count=5)), 'days')"
```

如果输出类似 `OK: 5 days` 说明安装成功。

如果报错：
- `ModuleNotFoundError` → 重新 `pip install`
- `Token error` → 检查 `.env` 文件是否正确
- 其他 → 查看常见问题

## 数据源说明

默认优先级：`本地Parquet → Tushare → AkShare`

- **Tushare**：免费账号有基础额度，高级接口（如分笔数据）需要付费积分
- **AkShare**：无需token，覆盖范围广，依赖东方财富/新浪等数据源
- **本地Parquet**：优先使用，如已配置 `/mnt/d/A股全数据260320/` 可大幅减少API调用

---

## 快速验证回测

```bash
cd DeepTraderV2
python jq_trader/examples/demo.py
```

正常情况下会输出回测结果。
