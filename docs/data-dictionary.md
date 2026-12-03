# 数据字典

逐文件定义 CSV 字段。**修改字段前必须先修改本文档，再修改数据。**

阅读约定：

- 「必填」= 该字段不允许为空字段；「选填」允许空字段（空 = 未提供）。
- 类型与枚举定义见 [data-conventions.md](data-conventions.md)。
- 标注 (FK) 的字段引用其他文件主键，校验脚本检查引用存在。
- 「唯一键」= 文件内不允许重复的字段组合。

本文档第 1～8 节为 `stock/` 目录的字段定义（Phase 2 数据以此为基准）；第 9～13 节为其他业务的**规划字段**（Phase 3 落地时如有调整，以更新后的本文档为准）。

## 1. instruments.csv（金融标的，以股票为例）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| instrument_id | 标的唯一 ID | ID | 是 | STK001 | 前缀 STK，全局唯一 |
| exchange | 交易所 | 枚举 | 是 | SSE | SSE / SZSE / BSE |
| security_code | 证券代码 | 字符串 | 是 | 600000 | 保留前导零，如 000001 |
| security_name | 证券简称 | 字符串 | 是 | 浦发银行 | 采用交易所公布简称，须核实来源；风险警示股票名称自带 ST 前缀 |
| board | 上市板块 | 枚举 | 是 | MAIN | MAIN / STAR / CHINEXT / BSE |
| instrument_type | 业务类型 | 枚举 | 是 | STOCK | 本文件固定 STOCK |
| currency | 交易币种 | 枚举 | 是 | CNY | |
| lot_size | 交易单位（股/手） | 整数 | 是 | 100 | A 股标准申报单位；科创板等特殊申报规则以交易所业务规则为准，使用方结合 board 字段处理 |
| price_tick | 最小变动价位（元） | 价格 | 是 | 0.01 | |
| status | 交易状态 | 枚举 | 是 | ACTIVE | ACTIVE / SUSPENDED / DELISTED；停牌状态属模拟业务状态，模拟口径须在 CHANGELOG 注明 |

唯一键：`instrument_id`；同时约束 `exchange + security_code` 不重复。

## 2. accounts.csv（账户）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| account_id | 账户唯一 ID | ID | 是 | ACC001 | 前缀 ACC，全局唯一 |
| account_name | 账户名称 | 字符串 | 是 | 股票账户A | 中文，供人阅读 |
| account_type | 账户类型 | 枚举 | 是 | STOCK | STOCK = 普通账户，CREDIT = 信用账户 |
| market | 所属市场 | 枚举 | 是 | SSE | 股东账户所属交易所 |
| status | 状态 | 枚举 | 是 | ACTIVE | ACTIVE / INACTIVE |

唯一键：`account_id`。

说明：账户编号为虚拟编号，格式贴近真实业务规范；不录入任何真实客户信息。信用账户的负债、担保品等业务状态第一阶段不展开，如需要按新增文件处理。

## 3. products.csv（产品）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| product_id | 产品唯一 ID | ID | 是 | PRD001 | 前缀 PRD，全局唯一 |
| product_name | 产品名称 | 字符串 | 是 | 自营产品A | 虚构名称，体现典型业务差异 |
| product_type | 产品类型 | 枚举 | 是 | PROPRIETARY | PROPRIETARY / ASSET_MANAGEMENT |
| status | 状态 | 枚举 | 是 | ACTIVE | ACTIVE / INACTIVE |

唯一键：`product_id`。

## 4. portfolios.csv（组合）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| portfolio_id | 组合唯一 ID | ID | 是 | PFT001 | 前缀 PFT，全局唯一 |
| portfolio_name | 组合名称 | 字符串 | 是 | 股票组合A | |
| product_id | 所属产品 | ID (FK) | 是 | PRD001 | → products.product_id |
| portfolio_type | 组合类型 | 枚举 | 是 | STOCK | STOCK / BOND / FUND / FUTURES / MIXED |
| status | 状态 | 枚举 | 是 | ACTIVE | ACTIVE / INACTIVE |

唯一键：`portfolio_id`；一个产品可有多个组合。

## 5. product_accounts.csv（产品-账户关系）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| product_id | 产品 ID | ID (FK) | 是 | PRD001 | → products.product_id |
| account_id | 账户 ID | ID (FK) | 是 | ACC001 | → accounts.account_id |
| valid_from | 生效日 | 日期 | 是 | 2026-01-01 | |
| valid_to | 失效日 | 日期 | 否 | （空） | 空 = 长期有效 |

唯一键：`product_id + account_id`（第一阶段同一对只维护一行当前有效关系）。

## 6. portfolio_accounts.csv（组合-账户关系）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| portfolio_id | 组合 ID | ID (FK) | 是 | PFT001 | → portfolios.portfolio_id |
| account_id | 账户 ID | ID (FK) | 是 | ACC001 | → accounts.account_id |
| valid_from | 生效日 | 日期 | 是 | 2026-01-01 | |
| valid_to | 失效日 | 日期 | 否 | （空） | 空 = 长期有效 |

唯一键：`portfolio_id + account_id`。

## 7. initial_balances.csv（账户初始资金）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| account_id | 账户 ID | ID (FK) | 是 | ACC001 | → accounts.account_id |
| currency | 币种 | 枚举 | 是 | CNY | |
| total_balance | 总资金 | 金额 | 是 | 10000000.00 | |
| available_balance | 可用资金 | 金额 | 是 | 8000000.00 | |
| frozen_balance | 冻结资金 | 金额 | 是 | 2000000.00 | |

唯一键：`account_id + currency`。

约束：`available_balance + frozen_balance = total_balance`，三项均 ≥ 0。

## 8. initial_positions.csv（账户初始持仓）

| 字段 | 含义 | 类型 | 必填 | 示例 | 说明 |
|---|---|---|---|---|---|
| account_id | 账户 ID | ID (FK) | 是 | ACC001 | → accounts.account_id |
| instrument_id | 标的 ID | ID (FK) | 是 | STK001 | → 本目录 instruments.instrument_id |
| position_direction | 持仓方向 | 枚举 | 是 | LONG | A 股现货仅 LONG；字段保留以统一各业务口径 |
| total_quantity | 总持仓（股） | 数量 | 是 | 100000 | |
| available_quantity | 可用持仓（股） | 数量 | 是 | 80000 | |
| frozen_quantity | 冻结持仓（股） | 数量 | 是 | 20000 | |
| avg_cost | 平均成本价（元） | 价格 | 是 | 10.015 | 成本均价允许最多 4 位小数（多笔成交均值可能非 tick 对齐） |

唯一键：`account_id + instrument_id + position_direction`。

约束：`available_quantity + frozen_quantity = total_quantity`；数量 ≥ 0；`avg_cost` ≥ 0；标的必须存在于本目录 instruments。

## 9. bond/instruments.csv（债券标的，Phase 3 规划）

| 字段 | 含义 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| instrument_id | 标的 ID | ID | 是 | 前缀 BND |
| exchange | 交易所 | 枚举 | 是 | SSE / SZSE |
| security_code | 证券代码 | 字符串 | 是 | 保留前导零 |
| security_name | 债券简称 | 字符串 | 是 | 真实简称，须核实 |
| bond_type | 债券类型 | 枚举 | 是 | TREASURY / LOCAL_GOVERNMENT / FINANCIAL / CREDIT |
| instrument_type | 业务类型 | 枚举 | 是 | 本文件固定 BOND |
| currency | 币种 | 枚举 | 是 | CNY |
| face_value | 面值（元） | 金额 | 是 | 通常 100.00 |
| coupon_rate | 票面利率（%，年化） | 十进制 | 视类型 | 附息债必填；贴现/零息债留空 |
| value_date | 起息日 | 日期 | 否 | |
| maturity_date | 到期日 | 日期 | 是 | |
| price_tick | 最小变动价位 | 价格 | 是 | |
| trading_unit | 申报单位（张） | 整数 | 是 | 落地时按交易所规则核实后填写 |
| status | 状态 | 枚举 | 是 | ACTIVE / DELISTED |

## 10. fund/instruments.csv（基金标的，Phase 3 规划）

| 字段 | 含义 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| instrument_id | 标的 ID | ID | 是 | 前缀 FND |
| exchange | 交易所 | 枚举 | 是 | SSE / SZSE |
| security_code | 基金代码 | 字符串 | 是 | 保留前导零 |
| security_name | 基金简称 | 字符串 | 是 | 真实简称，须核实 |
| fund_type | 基金类型 | 枚举 | 是 | ETF / LOF / MONEY_MARKET / BOND_FUND |
| instrument_type | 业务类型 | 枚举 | 是 | 本文件固定 FUND |
| subscribe_redeem | 申赎方式 | 枚举 | 是 | PRIMARY_ONLY / PRIMARY_AND_SECONDARY / SECONDARY_ONLY |
| underlying_index | 跟踪指数 | 字符串 | 否 | ETF 选填 |
| currency | 币种 | 枚举 | 是 | CNY |
| lot_size | 交易单位（份/手） | 整数 | 是 | |
| price_tick | 最小变动价位 | 价格 | 是 | |
| status | 状态 | 枚举 | 是 | ACTIVE / DELISTED |

## 11. futures/instruments.csv（期货合约，Phase 3 规划）

| 字段 | 含义 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| instrument_id | 合约 ID | ID | 是 | 前缀 FUT |
| exchange | 交易所 | 枚举 | 是 | CFFEX / SHFE / DCE / CZCE / GFEX |
| security_code | 合约代码 | 字符串 | 是 | 如 IF2612，以交易所公布为准 |
| security_name | 合约名称 | 字符串 | 是 | |
| futures_type | 期货类别 | 枚举 | 是 | STOCK_INDEX / TREASURY_BOND / COMMODITY |
| instrument_type | 业务类型 | 枚举 | 是 | 本文件固定 FUTURES |
| contract_month | 交割月份 | 月份 | 是 | YYYY-MM |
| contract_multiplier | 合约乘数/合约单位 | 十进制 | 是 | 每最小交易单位对应的标的数量 |
| price_tick | 最小变动价位 | 价格 | 是 | |
| last_trade_date | 最后交易日 | 日期 | 是 | 有效状态字段之一 |
| has_night_session | 是否有夜盘 | 布尔 | 是 | true / false |
| currency | 币种 | 枚举 | 是 | CNY |
| status | 状态 | 枚举 | 是 | ACTIVE / EXPIRED |

时效性约定：合约数据整体的数据基准日期记录在 CHANGELOG 对应版本条目；单条合约的有效状态由 `last_trade_date + status` 表达。

## 12. options/instruments.csv（期权合约，Phase 3 规划）

| 字段 | 含义 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| instrument_id | 合约 ID | ID | 是 | 前缀 OPT |
| exchange | 交易所 | 枚举 | 是 | CFFEX / SSE / SZSE 及商品期权交易所 |
| security_code | 合约代码 | 字符串 | 是 | 以交易所公布为准 |
| security_name | 合约名称 | 字符串 | 是 | |
| option_type | 期权方向 | 枚举 | 是 | CALL / PUT |
| instrument_type | 业务类型 | 枚举 | 是 | 本文件固定 OPTION |
| underlying_code | 标的合约代码 | 字符串 | 是 | 指数、ETF 或期货合约代码 |
| strike_price | 执行价格 | 价格 | 是 | |
| expiry_date | 到期日（行权日） | 日期 | 是 | |
| exercise_style | 行权方式 | 枚举 | 是 | EUROPEAN / AMERICAN |
| contract_multiplier | 合约乘数 | 十进制 | 是 | |
| price_tick | 最小变动价位 | 价格 | 是 | |
| currency | 币种 | 枚举 | 是 | CNY |
| status | 状态 | 枚举 | 是 | ACTIVE / EXPIRED |

## 13. 期货/期权初始状态（Phase 3 规划要点）

股票资金模型不直接套用于期货、期权，要点如下（落地时在本文档补充完整定义）：

- `futures/initial_balances.csv`：在股票字段基础上增加 `margin_occupied`（占用保证金），约束 `available + frozen + margin_occupied = total`。
- `futures/initial_positions.csv`：增加 `position_direction` 的 SHORT 取值（多空双向）、`open_price`（开仓均价）与 `margin`（该笔持仓占用保证金）。
- 期权初始状态在期权目录落地时定义买方权利金 / 卖方保证金模型，届时二选一并写入本文档。
- 账户、产品、组合及关系文件复用通用结构，仅 `account_type` 等枚举取值扩展。

以上规划字段在 Phase 3 落地时如需调整，以更新后的本文档为准并记录 CHANGELOG。
