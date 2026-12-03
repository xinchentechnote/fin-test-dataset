# 金融系统标准测试数据集

一套由产品、开发、测试三方共同维护、共同使用的金融系统标准测试数据集。

## 项目解决什么问题

在金融系统研发过程中，产品、开发、测试各自维护测试账户、产品、组合和标的，导致：

1. 产品描述需求时业务对象和数据背景不统一。
2. 开发自测需要重新构造业务数据。
3. 测试重复准备基础数据，难以复用开发阶段数据。
4. 不同人员使用不同账户、产品和标的，沟通成本高。
5. 相同业务场景在不同环境下难以复现。
6. 新人理解系统业务对象及关系耗时较长。

本项目用一套统一维护的标准测试数据解决上述问题：

> **Standard Test Dataset First：以标准测试数据作为产品需求描述、开发理解与自测、测试全面验证的共同基础。**

## 项目定位

这是一套数据集，不是一个平台：

- ✅ 只维护一套简单、清晰、可复用、可持续演进的标准测试数据（CSV + Markdown + Git）。
- ❌ 不是金融主数据管理平台，不含数据库、Web 管理系统、微服务。
- ❌ 不是测试管理平台，不含测试执行与报告能力。
- ❌ 不包含规则引擎、DSL、代码生成等能力。

## 支持的业务类型

第一阶段覆盖中国境内证券与期货市场的代表性样本（不追求覆盖所有品种）：

| 业务类型 | 目录 | 覆盖市场 | 状态 |
|---|---|---|---|
| 股票 | `stock/` | SSE / SZSE / BSE | ✅ 已提供（v0.2.0） |
| 债券 | `bond/` | SSE / SZSE | Phase 3 按需 |
| 基金 | `fund/` | SSE / SZSE | Phase 3 按需 |
| 期货 | `futures/` | CFFEX / SHFE / DCE / CZCE / GFEX | Phase 3 按需 |
| 期权 | `options/` | CFFEX / SSE / SZSE 及商品期权 | Phase 3 按需 |

某交易场所不存在某业务类型时，在文档中标记为不适用，不为填满目录而虚构数据。

## 数据策略

真实业务属性，虚拟业务关系，模拟业务状态：

| 数据类型 | 策略 |
|---|---|
| 股票、债券、基金标的 | 优先采用真实公开标的及代码，属性核实后维护 |
| 期货、期权合约 | 优先采用真实合约及业务属性，注明数据基准日期或有效状态 |
| 账户 | 使用符合业务格式的虚拟编号 |
| 产品、组合 | 可以虚构，体现典型业务差异 |
| 资金、持仓等业务状态 | 模拟，保持基本业务自洽 |

禁止使用真实客户账户、真实个人信息或未经授权的生产数据。

## 如何使用标准数据

在需求、自测和用例中直接引用标准数据 ID，不再各自定义业务背景：

```text
【标准数据引用】
业务类型：股票交易
数据集：stock
产品：PRD001（自营产品A）
账户：ACC001（股票账户A，SSE）
组合：PFT001（股票组合A）
标的：STK001（600000 浦发银行，SSE）
初始状态：ACC001 初始资金 10000000.00 CNY（可用 8000000.00），持有 STK001 100000 股（可用 80000）
```

> 股票数据集已提供（`stock/`，v0.2.0）；引用时以对应业务目录的 CSV 实际内容为准。

详细指引见 [docs/usage-guide.md](docs/usage-guide.md) 与 [docs/examples.md](docs/examples.md)。

## 目录结构

```text
fin-test-dataset/
├── README.md            # 项目说明（本文件）
├── CHANGELOG.md         # 数据与文档变更记录
├── CONTRIBUTING.md      # 数据维护流程与规范
├── docs/
│   ├── data-model.md        # 数据对象与关系模型
│   ├── data-dictionary.md   # 各 CSV 文件字段字典
│   ├── data-conventions.md  # 编码、字段类型、枚举、空值等统一规范
│   ├── usage-guide.md       # 产品 / 开发 / 测试使用指引
│   └── examples.md          # 三方使用示例
├── stock/               # 股票业务标准数据（Phase 2）
├── bond/                # 债券业务标准数据（Phase 3 按需）
├── fund/                # 基金业务标准数据（Phase 3 按需）
├── futures/             # 期货业务标准数据（Phase 3 按需）
├── options/             # 期权业务标准数据（Phase 3 按需）
└── tools/
    └── validate.py      # 数据质量校验脚本（Phase 4）
```

目录随数据一起创建，不为未来扩展预留空目录和空文件。

## 如何增加或修改数据

见 [CONTRIBUTING.md](CONTRIBUTING.md)。核心规则：

1. CSV 是唯一正式数据格式（UTF-8 编码），XLSX 不入库。
2. 先改文档（数据字典），再改数据；所有变更登记 CHANGELOG。
3. 标准数据保持稳定：不物理删除，只通过 `status` 下线；ID 永不复用。
4. 提交前运行 `python tools/validate.py`（Phase 4 提供）。

## 质量校验

```bash
python tools/validate.py
```

Phase 4 提供，只做基础数据质量检查（可解析、必填、ID 重复、引用存在、枚举合法、日期数值格式、资金持仓自洽、关联有效），失败时输出文件、行号、字段和原因。校验工具只发现错误，不建设数据管理系统。

## 文档导航

| 文档 | 内容 |
|---|---|
| [docs/data-model.md](docs/data-model.md) | Instrument / Account / Product / Portfolio 及关系模型 |
| [docs/data-dictionary.md](docs/data-dictionary.md) | 每个 CSV 文件的字段定义与约束 |
| [docs/data-conventions.md](docs/data-conventions.md) | CSV 格式、ID、日期、金额、枚举、空值规范 |
| [docs/usage-guide.md](docs/usage-guide.md) | 产品 / 开发 / 测试如何引用标准数据 |
| [docs/examples.md](docs/examples.md) | 同一套数据服务三方使用的完整示例 |

## 路线图

| 阶段 | 内容 | 状态 |
|---|---|---|
| Phase 1 | 项目结构与规范设计 | ✅ 完成（v0.1.0） |
| Phase 2 | 股票业务完整样本数据 | ✅ 完成（v0.2.0） |
| Phase 3 | 债券 / 基金 / 期货 / 期权样本 | 待开始 |
| Phase 4 | 数据质量校验脚本 | 待开始 |
| Phase 5 | 三方使用示例完善 | 待开始 |
