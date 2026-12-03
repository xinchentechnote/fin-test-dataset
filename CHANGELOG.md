# 更新日志

本文件记录标准测试数据集的全部变更。**所有数据与文档变更必须在此登记。**

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号采用语义化版本（数据集整体作为一个版本单元）。

## [Unreleased]

（无）

## [0.2.0] - 2026-12-03

### 新增（Phase 2：股票业务标准数据）

- 新增 `stock/` 目录 8 个 CSV：instruments、accounts、products、portfolios、product_accounts、portfolio_accounts、initial_balances、initial_positions（UTF-8 带 BOM）。
- 标的 8 只（STK001～STK008）：覆盖 SSE / SZSE / BSE 三个交易所、MAIN / STAR / CHINEXT / BSE 四个板块、高低价格区间与前导零代码。
- 账户 3 个：ACC001 股票账户A（SSE）、ACC002 股票账户B（SZSE）、ACC003 信用账户A（CREDIT，SSE）。
- 产品 2 个：PRD001 自营产品A、PRD002 资管产品A；组合 3 个：PFT001 / PFT002 同属 PRD001，PFT003 属于 PRD002。
- 产品-账户关系 3 条、组合-账户关系 3 条（valid_from 2026-01-01，长期有效）。
- 初始资金 3 条、初始持仓 7 条，全部满足 available + frozen = total；持仓账户的市场与标的交易所一致；ACC002 持有模拟停牌标的且持仓全部冻结。
- 数据自洽校验通过（临时脚本，覆盖格式、必填、唯一键、枚举、引用、金额/数量格式与自洽约束）；正式校验脚本于 Phase 4 提供。

### 数据基准与模拟项说明

- 标的代码与简称核实基准日期：2026-12-03，来源为公开行情平台检索（如 [东方财富万科A行情页](https://quote.eastmoney.com/sz000002.html)）；贝特瑞北交所代码已由 835185 切换为 920185，本数据集采用新代码。
- STK008（000002 万科A）`status=SUSPENDED` 为**模拟停牌**（真实状态为正常交易），用于停牌类场景测试；ACC002 对其持仓同步模拟为全部冻结（available=0）。
- 初始资金、持仓数量与平均成本（avg_cost）均为模拟值，不对应任何真实账户或真实交易。
- 各标的 lot_size 统一 100 股、price_tick 0.01 元；科创板、北交所等特殊申报规则以交易所业务规则为准（见数据字典 instruments 说明）。

### 文档同步

- README：业务类型表与路线图更新；usage-guide 第 5 节替换为实际标的对照表；examples 标注数据版本与基准日期。

## [0.1.0] - 2026-12-03

### 新增（Phase 1：项目结构与规范设计）

- 初始化项目结构与 README、CHANGELOG、CONTRIBUTING。
- 新增 docs/data-model.md：定义 Instrument / Account / Product / Portfolio / 关系 / 初始状态六类对象及关系模型。
- 新增 docs/data-dictionary.md：定义 stock 目录 8 个 CSV 的字段，以及债券、基金、期货、期权的规划字段。
- 新增 docs/data-conventions.md：CSV 编码格式、ID、日期、金额、枚举注册表、空值与数据演进规范。
- 新增 docs/usage-guide.md 与 docs/examples.md：三方使用指引与示例。
- 明确关键约定：CSV（UTF-8 带 BOM）为唯一正式数据格式；ID 全仓库唯一、永不复用；数据下线改 status 不物理删除。

### 说明

- 本阶段不包含业务 CSV 数据（Phase 2 提供股票样本）与校验脚本（Phase 4 提供）。
- 债券、基金、期货、期权目录为 Phase 3 按需创建，不提前建空目录。
