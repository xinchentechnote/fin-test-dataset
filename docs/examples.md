# 使用示例

展示同一套标准数据如何服务于产品、开发、测试三方。示例以股票业务为样板，另附期货与期权场景；文中 ID 与数值与各目录实际数据一致（数据基准日期 2026-12-03，模拟项见 CHANGELOG）。

## 示例背景（假设的股票交易风控需求）

> 「对自营产品下的股票账户增加集中度风控：单一账户持有单一标的的市值占账户总资产的比例不得超过 60%；超过时禁止该账户对该标的的新增买入委托。」

## 1. 产品需求描述

需求文档摘录：

```text
【标准数据引用】
业务类型：股票交易
数据集：stock
产品：PRD001（自营产品A）
组合：PFT001（股票组合A）、PFT002（债券组合A）
账户：ACC001（股票账户A，SSE）、ACC003（信用账户A，SSE）
标的：STK001（600000 浦发银行）、STK002（600036 招商银行）、STK003（000001 平安银行）

业务规则：
- 账户 ACC001 持有单一标的市值 / 账户总资产 > 60% 时，禁止该账户对该标的新增买入委托。
- 冻结持仓（初始状态：ACC001 持有 STK001 冻结 20000 股）不可卖出，但计入集中度分子。
- 信用账户 ACC003 不适用本规则（担保品账户口径另行定义）。
```

产品侧没有定义任何新账户或标的，业务背景完全来自标准数据集，评审时数据口径可追溯。

## 2. 开发理解与自测

开发从标准数据可直接得到自测基线：

- ACC001 初始资金：总 10000000.00，可用 8000000.00，冻结 2000000.00。
- ACC001 初始持仓：STK001 100000 股（可用 80000）、STK002 50000 股（全部可用）。
- 集中度计算所需的市场价格为测试输入（标准数据集不维护实时行情），本地自测可用 `avg_cost` 或约定固定测试价格。

自测场景构造：

- 买入 STK001 100 股，集中度上升但未超限 → 委托成功。
- 加仓 STK001 至超过 60% → 委托被拒。
- 恰好 60% 的边界构造（用约定测试价格反推委托数量）。
- 可用资金不足（冻结 2000000.00 不可用）→ 委托被拒。

## 3. 测试用例设计

| 用例 | 前置（标准数据） | 操作 | 预期 |
|---|---|---|---|
| TC01 正常买入 | ACC001 + STK001 | 买入 STK001 100 股 | 委托成功 |
| TC02 超限拦截 | ACC001 加仓 STK001 使集中度 > 60% | 买入 | 委托拒绝 |
| TC03 恰好 60% | 用测试价格精确构造 | 买入 | 边界行为符合约定 |
| TC04 冻结持仓口径 | ACC001 的 STK001 含冻结 20000 股 | 计算集中度 | 分子计入冻结持仓 |
| TC05 业务隔离 | ACC001（股票账户） | 下发期货委托 | 拒绝（跨业务数据集隔离） |
| TC06 停牌标的 | STK008（000002 万科A，模拟停牌，ACC002 持仓全部冻结） | 买入 / 卖出 | 委托拒绝 |
| TC07 前导零回归 | STK003（000001 平安银行） | 委托回报核对代码 | 代码保持 000001 |

测试在此基础上继续扩展并发、重复、乱序等场景，不限于标准数据。

## 4. 数据演进示例

若评审提出「组合维度集中度」场景：

- 现有数据已可表达：PFT001 关联 ACC001，组合持仓 = 关联账户持仓汇总，无需新增数据。
- 若需要组合维度的独立持仓起点，则按 CONTRIBUTING.md 增加组合维度初始状态文件（新文件 + 数据字典登记），不改变整体架构。

## 示例二（期货）：保证金与资金可用性风控

需求摘录（产品视角，全部引用 futures 数据集）：

```text
【标准数据引用】
业务类型：期货交易
数据集：futures
账户：ACC005（期货账户B，SHFE）、ACC006（期货账户C，DCE）
合约：FUT005（au2706 沪金2706，乘数 1000，有夜盘）、FUT006（cu2703 沪铜2703，乘数 5，有夜盘）、
      FUT007（m2703 豆粕2703，乘数 10，有夜盘）、FUT010（si2703 工业硅2703，乘数 5，无夜盘）

业务规则：
- 账户新开仓保证金超过可用资金时拒绝委托（ACC005 当前 available 7680000.00，
  占用保证金 2020000.00，由 cu2703 空头与 au2706 多头构成）。
- 无夜盘品种（如 si2703）委托时段限制为日盘。
```

开发自测：用 FUT006 空头 10 手（open_price 92000.0，margin 460000.00）验证保证金占用与可用水位的扣减口径；用 ACC004 的 IF2703 多头 5 手（3 手可用 / 2 手冻结）验证平仓手数校验。测试关注：保证金比例变化、双向持仓（LONG/SHORT）、夜盘时段边界、合约到期后 status 翻转。

## 示例三（期权）：买方持仓与到期场景

```text
【标准数据引用】
业务类型：期权交易
数据集：options
账户：ACC007（期权账户A，CFFEX）、ACC008（期权账户B，DCE）
合约：OPT001（IO2703-C-4000，欧式，乘数 100）、OPT002（IO2703-P-4000）、
      OPT005（m2709c2900，美式，乘数 10，tick 0.5）

业务规则：期权买方持仓到期未行权自动失效；行权收益按 (标的结算价 - 执行价) × 乘数 × 张数 计算。
```

测试关注：欧式（OPT001～004，仅到期日可行权）与美式（OPT005/006，到期前任意交易日可行权）的行为差异、权利金均价（premium_avg_cost）口径、冻结持仓（ACC008 的 OPT005 有 20 张冻结）不可行权。

## 示例四：自动化测试中的数据集使用

数据集进入 CI 流程的方式：`validate.py 门禁 → 按业务目录加载 → 以 initial_* 初始化环境 → 执行交易/风控用例`。测试代码只依赖**稳定的 ID 与初始状态**（数据契约见 usage-guide 第 6 节），扩展场景在运行时合成，不修改仓库文件。

```python
# tests/conftest.py —— 标准数据集加载为 pytest fixtures
import csv
from decimal import Decimal
from pathlib import Path

import pytest

DATASET = Path(__file__).parents[1] / "stock"


def _read(name: str):
    with open(DATASET / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="session")
def instruments() -> dict:
    return {row["instrument_id"]: row for row in _read("instruments.csv")}


@pytest.fixture(scope="session")
def accounts() -> dict:
    return {row["account_id"]: row for row in _read("accounts.csv")}


@pytest.fixture(scope="session")
def initial_balances() -> dict:
    return {row["account_id"]: row for row in _read("initial_balances.csv")}


@pytest.fixture(scope="session")
def initial_positions() -> dict:
    positions = {}
    for row in _read("initial_positions.csv"):
        positions.setdefault(row["account_id"], []).append(row)
    return positions


# tests/test_risk_baseline.py —— 风控用例的静态前置断言
def test_suspended_instrument_blocked(instruments):
    """TC06 停牌拦截：STK008 为模拟停牌样本（CHANGELOG v0.2.0）。"""
    assert instruments["STK008"]["status"] == "SUSPENDED"


def test_acc001_balance_consistent(initial_balances):
    """资金自洽：可用 + 冻结 = 总资金（与校验脚本同一约束）。"""
    bal = initial_balances["ACC001"]
    assert (Decimal(bal["available_balance"]) + Decimal(bal["frozen_balance"])
            == Decimal(bal["total_balance"]))


def test_acc001_frozen_position_available(initial_positions):
    """TC04 冻结持仓口径：ACC001 的 STK001 含 20000 股冻结。"""
    pos = {p["instrument_id"]: p for p in initial_positions["ACC001"]}
    stk001 = pos["STK001"]
    assert int(stk001["total_quantity"]) - int(stk001["available_quantity"]) == 20000


def test_business_isolation(accounts, instruments):
    """TC05 业务隔离：股票账户的 market 与所持标的交易所一致。"""
    assert accounts["ACC001"]["market"] == "SSE"
    assert instruments["STK001"]["exchange"] == "SSE"
```

工程约定：

- CI 第一步运行 `python3 tools/validate.py`，数据基线无效则直接失败，用例结果才可信。
- 断言引用 **ID + 初始状态值**（如 ACC001 的冻结资金 2000000.00），不引用名称与行序；数据演进时用例不失效。
- 被测系统（交易/风控）的自动化环境用 `initial_*` 文件做**初始化种子**，保证「用例前置 = 标准初始状态」在本地与 CI 一致。
- 并发、乱序、重复等扩展场景的输入数据在测试代码中运行时合成，不回流仓库；确有沉淀价值的样本走 CONTRIBUTING 流程。

---

> 本文件为 v0.5.0；新增业务场景示例请按 CONTRIBUTING.md 流程补充，保持「引用块 + 规则 + 三方关注点」的结构。
