# 数据模型

定义标准测试数据集中的业务对象、对象关系与文件映射。字段级定义见 [data-dictionary.md](data-dictionary.md)，格式规范见 [data-conventions.md](data-conventions.md)。

## 一、业务对象

| 对象 | 含义 | 数据策略 | 说明 |
|---|---|---|---|
| Instrument 金融标的 | 可交易对象：股票、债券、基金、期货、期权 | 优先真实标的及代码 | 每个标的属于一个交易所 |
| Account 账户 | 业务交易账户 | 虚拟编号，格式贴近真实业务 | 账户 ≠ 市场权限 ≠ 交易资格，第一阶段只维护必要字段 |
| Product 产品 | 业务产品（自营、资管等） | 可虚构 | 产品是业务与资金的组织单元 |
| Portfolio 组合 | 产品下的投资组合 | 可虚构 | 一个产品可拥有多个组合 |
| Relationship 关系 | 对象之间的关联 | 单独文件维护 | 不把关联信息重复写进主数据 |
| Initial State 初始状态 | 资金、持仓等模拟初始业务状态 | 模拟 | 必须与基础对象自洽 |

### 1. Product 与 Portfolio 为什么分开

- Product 是对外业务产品（策略/法人层面），Portfolio 是产品内部按资产类别或策略划分的组合。
- 一个 Product 拥有多个 Portfolio；风控与核算口径常落在组合维度。
- 两者合并会导致需求描述与风控核算口径无法对齐。

### 2. 关系为什么单独维护

- 主数据（账户、产品、组合、标的）保持稳定，关联关系按业务变化调整并可带有效期。
- 关系文件天然支持多对多：一个产品可关联多个账户，一个账户可服务多个产品和组合，不强制树形结构。

## 二、关系模型

```mermaid
erDiagram
    PRODUCT     ||--o{ PORTFOLIO         : "拥有 1:N（portfolios.product_id）"
    PRODUCT     ||--o{ PRODUCT_ACCOUNT   : "产品-账户 多对多"
    ACCOUNT     ||--o{ PRODUCT_ACCOUNT   : "产品-账户 多对多"
    PORTFOLIO   ||--o{ PORTFOLIO_ACCOUNT : "组合-账户 多对多"
    ACCOUNT     ||--o{ PORTFOLIO_ACCOUNT : "组合-账户 多对多"
    ACCOUNT     ||--o{ INITIAL_BALANCE   : "初始资金（按币种）"
    ACCOUNT     ||--o{ INITIAL_POSITION  : "初始持仓"
    INSTRUMENT  ||--o{ INITIAL_POSITION  : "被持仓"
```

| 关系 | 落地文件 | 基数 | 语义 |
|---|---|---|---|
| Product – Portfolio | `portfolios.csv`（product_id 外键） | 1 : N | 一个产品拥有多个组合 |
| Product – Account | `product_accounts.csv` | M : N | 产品可以使用哪些账户 |
| Portfolio – Account | `portfolio_accounts.csv` | M : N | 组合可以使用哪些账户 |
| Account – Balance | `initial_balances.csv` | 1 : N（按币种） | 账户初始资金 |
| Account – Instrument – Position | `initial_positions.csv` | M : N（按方向） | 账户对标的的初始持仓 |

有效期规则：

- 关系文件带 `valid_from` / `valid_to`，`valid_to` 为空表示长期有效。
- 第一阶段约定：同一对象对只维护一行（表示当前有效关系），`valid_to` 一般留空；历史沿革通过 CHANGELOG 记录。未来如需多行区间表达历史，再扩展校验规则。

## 三、业务隔离与 ID 规则

- 每个业务类型目录（stock、bond、fund、futures、options）是一个**自包含数据集**：标的、账户、产品、组合、关系、初始状态都在本目录内闭环。
- 不同业务目录的数据相互隔离，直接用于验证业务隔离场景（如股票账户不应交易期货标的）。
- **ID 全仓库全局唯一**（校验脚本跨目录检查），避免同一 ID 在不同目录含义不同；新增 ID 前先检索现有数据，序号顺延不重号。
- 编号约定：标的按类型前缀 `STK` / `BND` / `FND` / `FUT` / `OPT`，账户 `ACC`、产品 `PRD`、组合 `PFT`，统一 3 位数字序号（如 `STK001`、`ACC003`）。
- 账户、市场权限、交易资格是不同概念；第一阶段不展开复杂权限模型，只在账户文件维护必要字段。

## 四、初始状态与基础对象的关联

- `initial_balances.csv` 按 `account_id` + `currency` 关联账户。
- `initial_positions.csv` 按 `account_id` + `instrument_id`（+ 方向）关联账户与标的；组合维度的持仓归属通过 `portfolio_accounts.csv` 推导，第一阶段不单独维护组合级持仓。
- 组合维度的资产与持仓汇总，由使用方按「组合 → 关系 → 账户 → 初始状态」链路推导。

自洽约束（Phase 4 校验脚本逐条检查）：

1. 资金：`available_balance + frozen_balance = total_balance`，且三项 ≥ 0。
2. 持仓：`available_quantity + frozen_quantity = total_quantity`，且三项 ≥ 0。
3. 持仓引用的账户与标的必须存在；初始持仓标的的状态通常应为 ACTIVE（DELISTED / EXPIRED 允许存在但校验告警）。
4. 关系文件引用的产品、组合、账户必须存在。
5. 期货、期权目录的资金模型在其字典中单独定义（如期货引入占用保证金口径），不套用股票资金模型。

## 五、对象与文件的映射

每个业务目录内的文件名与含义全局一致：

| 文件 | 承载内容 | 唯一键 |
|---|---|---|
| `instruments.csv` | 金融标的 | instrument_id（股票另要求 exchange + security_code 唯一） |
| `accounts.csv` | 账户 | account_id |
| `products.csv` | 产品 | product_id |
| `portfolios.csv` | 组合 | portfolio_id |
| `product_accounts.csv` | 产品-账户关系 | product_id + account_id |
| `portfolio_accounts.csv` | 组合-账户关系 | portfolio_id + account_id |
| `initial_balances.csv` | 账户初始资金 | account_id + currency |
| `initial_positions.csv` | 账户初始持仓 | account_id + instrument_id + position_direction |

各业务目录的文件集合可按需裁剪（如债券目录第一阶段可以只维护 `instruments.csv` 与初始状态），但同一文件名在各目录的字段含义保持一致。
