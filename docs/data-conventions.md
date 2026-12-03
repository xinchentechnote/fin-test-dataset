# 数据规范

统一约定所有 CSV 文件的格式、字段类型、枚举、空值与演进规则。新增或修改数据必须遵循本规范。

## 1. 文件格式

| 项 | 约定 | 说明 |
|---|---|---|
| 编码 | UTF-8（带 BOM） | 保证 Excel / WPS 双击直接打开中文不乱码；程序解析请使用容错 BOM 的方式，如 Python `encoding="utf-8-sig"` |
| 分隔符 | 英文半角逗号 `,` | |
| 表头 | 第一行为字段名，英文 snake_case | 不允许注释行 |
| 行尾 | LF 或 CRLF 均可 | 仓库内由 Git 统一为 LF |
| 换行内嵌 | 不允许 | 字段值不得包含换行符 |
| 转义 | 字段含逗号或双引号时用双引号包裹，内部双引号双写 | 标准 CSV 转义 |
| 文件粒度 | 每个文件只维护一种业务对象或一种关系 | 文件名小写英文 + snake_case |

禁止事项：

- 不使用 XLSX 作为正式数据文件（本地临时使用可以，不入库）。
- 不在 CSV 中写 `#` 注释行；数据背景信息写进 docs 与 CHANGELOG。
- 不在一个字段中塞多个 ID（如 `ACC001,ACC002`）；多值关系建模为关系文件。
- 不使用复杂嵌套 JSON 作为 CSV 字段。

## 2. ID 规范

- ID 全仓库唯一、稳定、可读，**一旦分配永不复用**。
- 下线不删除：把 `status` 改为 INACTIVE / DELISTED / EXPIRED，保留历史可追溯。
- 前缀约定：标的 `STK` / `BND` / `FND` / `FUT` / `OPT`，账户 `ACC`、产品 `PRD`、组合 `PFT`，统一 3 位数字序号（如 `STK001`、`ACC012`）。
- 不设计复杂编码体系：不在 ID 中编码日期、市场、层级等信息。

## 3. 字段类型规范

| 类型 | 规范 | 合法示例 | 非法示例 |
|---|---|---|---|
| ID | 见第 2 节 | STK001 | `1` |
| 证券代码 | 字符串，保留前导零 | 000001 | 数字 `1`（前导零丢失） |
| 日期 | YYYY-MM-DD | 2026-01-01 | `2026/1/1` |
| 日期时间 | ISO 8601，北京时间 | 2026-01-01T09:30:00+08:00 | `2026-01-01 09:30` |
| 金额 | 十进制字符串，固定 2 位小数 | 10000000.00 | `1e7`、`10,000,000.00` |
| 价格 | 十进制字符串，交易价格按标的 price_tick 对齐 | 10.01 | `10.014`（违背 tick） |
| 成本/均价 | 十进制字符串，最多 4 位小数 | 10.015 | |
| 数量 | 非负整数 | 100000 | `100.5` |
| 布尔 | 小写 true / false | true | `TRUE`、`1` |
| 枚举 | 使用第 4 节注册表中的编码 | ACTIVE | `active` |
| 空值 | 空字段（两个连续逗号） | | `N/A`、`-`、`null` |

金额与价格一律是十进制字符串：

- 禁止科学计数法、千分位分隔符、负零。
- 不要用二进制浮点数运算结果直接写回（如 `0.1 + 0.2`），生成数据时使用十进制运算。

## 4. 枚举注册表（第一阶段）

校验脚本以本表为准；**新增枚举值必须先更新本表与数据字典，再写数据**。

| 枚举 | 适用字段 | 取值 | 含义 |
|---|---|---|---|
| exchange / market | instruments.exchange、accounts.market | SSE, SZSE, BSE, CFFEX, SHFE, DCE, CZCE, GFEX | 境内交易场所 |
| instrument_type | instruments.instrument_type | STOCK, BOND, FUND, FUTURES, OPTION | 业务类型 |
| board | 股票板块 | MAIN, STAR, CHINEXT, BSE | 主板 / 科创板 / 创业板 / 北交所 |
| bond_type | 债券类型 | TREASURY, LOCAL_GOVERNMENT, FINANCIAL, CREDIT | 国债 / 地方政府债 / 金融债 / 信用债 |
| fund_type | 基金类型 | ETF, LOF, MONEY_MARKET, BOND_FUND | |
| subscribe_redeem | 基金申赎方式 | PRIMARY_ONLY, PRIMARY_AND_SECONDARY, SECONDARY_ONLY | 仅一级申赎 / 一级申赎+二级交易 / 仅二级交易 |
| futures_type | 期货类别 | STOCK_INDEX, TREASURY_BOND, COMMODITY | |
| option_type | 期权方向 | CALL, PUT | 看涨 / 看跌 |
| exercise_style | 行权方式 | EUROPEAN, AMERICAN | 欧式 / 美式 |
| account_type | accounts.account_type | STOCK, CREDIT, FUTURES, OPTIONS | 普通 / 信用 / 期货 / 期权 |
| product_type | products.product_type | PROPRIETARY, ASSET_MANAGEMENT | 自营 / 资管 |
| portfolio_type | portfolios.portfolio_type | STOCK, BOND, FUND, FUTURES, MIXED | |
| instrument_status | instruments.status | ACTIVE, SUSPENDED, DELISTED, EXPIRED | 上市 / 停牌（模拟）/ 退市 / 到期（期货期权） |
| org_status | accounts、products、portfolios.status | ACTIVE, INACTIVE | 有效 / 下线 |
| position_direction | 持仓方向 | LONG, SHORT | A 股现货仅 LONG |
| currency | 币种 | CNY | 第一阶段仅人民币 |

状态字段在不同文件中统一命名 `status`，取值范围按对象区分（见数据字典）。

## 5. 时间与时效性

- 所有日期默认为北京时间（UTC+8）。
- 具有时效性的合约（期货、期权）必须带有效期字段（如 `contract_month`、`last_trade_date`、`expiry_date`）或以 `status=EXPIRED` 标注；数据集整体的数据基准日期记录在 CHANGELOG 对应版本条目中。
- 历史性字段（如退市日期）不允许编造，核实后填写；无法核实的留空并在 CHANGELOG 说明。

## 6. Excel / WPS 编辑注意事项

- 编辑保存后确认编码仍为 UTF-8，证券代码前导零未被吞掉（如 `000001` 变成 `1`）。
- 前导零风险高时，用「数据 → 导入文本」方式并把代码列指定为文本格式。
- 不要用 Excel 公式生成金额（浮点误差），数值直接以文本录入。
- 提交前运行校验脚本。

## 7. 数据演进规则

- **新增字段**：加在列末尾，先更新 data-dictionary.md 与枚举表，再改数据；新增必填列时同步补齐存量行。
- **删除或重命名字段**：属于破坏性变更，必须更新数据字典、CHANGELOG，并在提交说明中注明影响范围。
- **新增文件**：文件名按命名规范，先在数据字典登记字段定义，再创建文件录入数据。
- **新增业务类型目录**：按 CONTRIBUTING.md 流程执行，小样本起步。

## 8. 数据校验（已实现：tools/validate.py）

```bash
python3 tools/validate.py          # 校验全部业务目录
python3 tools/validate.py stock    # 只校验指定目录
```

脚本只依赖 Python 3 标准库，校验规则与本文档及数据字典一致：

1. CSV 可正常解析（编码、列数、转义）。
2. 必填字段非空。
3. ID 不重复（文件内唯一键 + 跨目录全局唯一）。
4. 关联 ID 存在（FK 引用）。
5. 枚举值合法（对照第 4 节注册表）。
6. 日期、日期时间格式合法。
7. 数量、金额、价格为合法数值。
8. 资金自洽：`available + frozen = total`（期货目录含保证金口径，见其字典）。
9. 持仓自洽：`available + frozen = total`；持仓引用的账户、标的存在。
10. 产品、组合、账户、标的之间的关联关系有效。

校验失败时输出具体文件、行号、字段和错误原因。校验工具只发现错误，不做数据修复、不做管理平台。
