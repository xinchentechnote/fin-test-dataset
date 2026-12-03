#!/usr/bin/env python3
"""金融系统标准测试数据集校验脚本。

用法：
    python3 tools/validate.py            # 校验全部业务目录
    python3 tools/validate.py stock      # 只校验指定目录（可多个）

只依赖 Python 3 标准库。校验规则与 docs/data-conventions.md（枚举注册表、
字段类型）和 docs/data-dictionary.md（各文件字段定义）保持一致；修改字段
时必须先改文档再改这里。

失败时输出 文件、行号、字段、原因，并以退出码 1 结束；告警不影响退出码。
"""

import csv
import re
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# 枚举注册表（与 docs/data-conventions.md 第 4 节一致）
# ---------------------------------------------------------------------------
ENUMS = {
    "exchange": {"SSE", "SZSE", "BSE", "CFFEX", "SHFE", "DCE", "CZCE", "GFEX"},
    "board": {"MAIN", "STAR", "CHINEXT", "BSE"},
    "instrument_type": {"STOCK", "BOND", "FUND", "FUTURES", "OPTION"},
    "instrument_status": {"ACTIVE", "SUSPENDED", "DELISTED", "EXPIRED"},
    "org_status": {"ACTIVE", "INACTIVE"},
    "account_type": {"STOCK", "CREDIT", "FUTURES", "OPTIONS"},
    "product_type": {"PROPRIETARY", "ASSET_MANAGEMENT"},
    "portfolio_type": {"STOCK", "BOND", "FUND", "FUTURES", "MIXED"},
    "position_direction": {"LONG", "SHORT"},
    "bond_type": {"TREASURY", "LOCAL_GOVERNMENT", "FINANCIAL", "CREDIT"},
    "fund_type": {"ETF", "LOF", "MONEY_MARKET", "BOND_FUND"},
    "subscribe_redeem": {"PRIMARY_ONLY", "PRIMARY_AND_SECONDARY", "SECONDARY_ONLY"},
    "futures_type": {"STOCK_INDEX", "TREASURY_BOND", "COMMODITY"},
    "option_type": {"CALL", "PUT"},
    "exercise_style": {"EUROPEAN", "AMERICAN"},
    "currency": {"CNY"},
}

# ---------------------------------------------------------------------------
# 字段类型（与 docs/data-conventions.md 第 3 节一致）
# ---------------------------------------------------------------------------
FORMATS = {
    "amount": re.compile(r"^\d+\.\d{2}$"),            # 金额：2 位小数十进制字符串
    "decimal": re.compile(r"^\d+(\.\d+)?$"),          # 一般十进制（乘数、利率等）
    "price": re.compile(r"^\d+(\.\d{1,4})?$"),        # 价格/成本：最多 4 位小数
    "qty": re.compile(r"^\d+$"),                      # 数量：非负整数
    "bool": re.compile(r"^(true|false)$"),
    "month": re.compile(r"^\d{4}-\d{2}$"),            # YYYY-MM
}

# 每个文件：cols 列定义；required 必填（缺省=全部，除 valid_to 类外按需排除）；
# enum 列→枚举名；fmt 列→格式；fk 列→(目标目录, 目标文件, 目标列)；
# unique 唯一键；inv 自洽约束函数名。
SCHEMAS = {
    ("stock", "instruments.csv"): {
        "cols": ["instrument_id", "exchange", "security_code", "security_name", "board",
                 "instrument_type", "currency", "lot_size", "price_tick", "status"],
        "enum": {"exchange": "exchange", "board": "board", "instrument_type": "instrument_type",
                 "currency": "currency", "status": "instrument_status"},
        "fmt": {"lot_size": "qty", "price_tick": "price"},
        "unique": ["instrument_id"],
        "id_class": "instrument_id",
    },
    ("stock", "accounts.csv"): {
        "cols": ["account_id", "account_name", "account_type", "market", "status"],
        "enum": {"account_type": "account_type", "market": "exchange", "status": "org_status"},
        "unique": ["account_id"],
        "id_class": "account_id",
    },
    ("stock", "products.csv"): {
        "cols": ["product_id", "product_name", "product_type", "status"],
        "enum": {"product_type": "product_type", "status": "org_status"},
        "unique": ["product_id"],
        "id_class": "product_id",
    },
    ("stock", "portfolios.csv"): {
        "cols": ["portfolio_id", "portfolio_name", "product_id", "portfolio_type", "status"],
        "enum": {"portfolio_type": "portfolio_type", "status": "org_status"},
        "fmt": {},
        "fk": {"product_id": ("stock", "products.csv", "product_id")},
        "unique": ["portfolio_id"],
        "id_class": "portfolio_id",
    },
    ("stock", "product_accounts.csv"): {
        "cols": ["product_id", "account_id", "valid_from", "valid_to"],
        "required": ["product_id", "account_id", "valid_from"],
        "fk": {"product_id": ("stock", "products.csv", "product_id"),
               "account_id": ("stock", "accounts.csv", "account_id")},
        "unique": ["product_id", "account_id"],
        "date": ["valid_from", "valid_to"],
    },
    ("stock", "portfolio_accounts.csv"): {
        "cols": ["portfolio_id", "account_id", "valid_from", "valid_to"],
        "required": ["portfolio_id", "account_id", "valid_from"],
        "fk": {"portfolio_id": ("stock", "portfolios.csv", "portfolio_id"),
               "account_id": ("stock", "accounts.csv", "account_id")},
        "unique": ["portfolio_id", "account_id"],
        "date": ["valid_from", "valid_to"],
    },
    ("stock", "initial_balances.csv"): {
        "cols": ["account_id", "currency", "total_balance", "available_balance", "frozen_balance"],
        "enum": {"currency": "currency"},
        "fmt": {"total_balance": "amount", "available_balance": "amount", "frozen_balance": "amount"},
        "fk": {"account_id": ("stock", "accounts.csv", "account_id")},
        "unique": ["account_id", "currency"],
        "inv": "inv_balance_stock",
    },
    ("stock", "initial_positions.csv"): {
        "cols": ["account_id", "instrument_id", "position_direction", "total_quantity",
                 "available_quantity", "frozen_quantity", "avg_cost"],
        "enum": {"position_direction": "position_direction"},
        "fmt": {"total_quantity": "qty", "available_quantity": "qty", "frozen_quantity": "qty",
                "avg_cost": "price"},
        "fk": {"account_id": ("stock", "accounts.csv", "account_id"),
               "instrument_id": ("stock", "instruments.csv", "instrument_id")},
        "unique": ["account_id", "instrument_id", "position_direction"],
        "inv": "inv_position",
    },
    ("bond", "instruments.csv"): {
        "cols": ["instrument_id", "exchange", "security_code", "security_name", "bond_type",
                 "instrument_type", "currency", "face_value", "coupon_rate", "value_date",
                 "maturity_date", "price_tick", "trading_unit", "status"],
        "required": ["instrument_id", "exchange", "security_code", "security_name", "bond_type",
                     "instrument_type", "currency", "face_value", "coupon_rate",
                     "maturity_date", "price_tick", "status"],
        "enum": {"exchange": "exchange", "bond_type": "bond_type",
                 "instrument_type": "instrument_type", "currency": "currency",
                 "status": "instrument_status"},
        "fmt": {"face_value": "amount", "coupon_rate": "decimal", "price_tick": "price",
                "trading_unit": "qty"},
        "unique": ["instrument_id"],
        "id_class": "instrument_id",
        "date": ["value_date", "maturity_date"],
    },
    ("fund", "instruments.csv"): {
        "cols": ["instrument_id", "exchange", "security_code", "security_name", "fund_type",
                 "instrument_type", "subscribe_redeem", "underlying_index", "currency",
                 "lot_size", "price_tick", "status"],
        "required": [c for c in ["instrument_id", "exchange", "security_code", "security_name",
                                 "fund_type", "instrument_type", "subscribe_redeem",
                                 "underlying_index", "currency", "lot_size", "price_tick", "status"]
                     if c != "underlying_index"],  # 跟踪指数仅 ETF 适用，选填
        "enum": {"exchange": "exchange", "fund_type": "fund_type",
                 "instrument_type": "instrument_type", "subscribe_redeem": "subscribe_redeem",
                 "currency": "currency", "status": "instrument_status"},
        "fmt": {"lot_size": "qty", "price_tick": "price"},
        "unique": ["instrument_id"],
        "id_class": "instrument_id",
    },
    ("futures", "instruments.csv"): {
        "cols": ["instrument_id", "exchange", "security_code", "security_name", "futures_type",
                 "instrument_type", "contract_month", "contract_multiplier", "price_tick",
                 "last_trade_date", "has_night_session", "currency", "status"],
        "enum": {"exchange": "exchange", "futures_type": "futures_type",
                 "instrument_type": "instrument_type", "currency": "currency",
                 "status": "instrument_status"},
        "fmt": {"contract_month": "month", "contract_multiplier": "decimal", "price_tick": "price",
                "has_night_session": "bool"},
        "unique": ["instrument_id"],
        "id_class": "instrument_id",
        "date": ["last_trade_date"],
    },
    ("futures", "accounts.csv"): {
        "cols": ["account_id", "account_name", "account_type", "market", "status"],
        "enum": {"account_type": "account_type", "market": "exchange", "status": "org_status"},
        "unique": ["account_id"],
        "id_class": "account_id",
    },
    ("futures", "initial_balances.csv"): {
        "cols": ["account_id", "currency", "total_balance", "available_balance", "frozen_balance",
                 "margin_occupied"],
        "enum": {"currency": "currency"},
        "fmt": {"total_balance": "amount", "available_balance": "amount", "frozen_balance": "amount",
                "margin_occupied": "amount"},
        "fk": {"account_id": ("futures", "accounts.csv", "account_id")},
        "unique": ["account_id", "currency"],
        "inv": "inv_balance_futures",
    },
    ("futures", "initial_positions.csv"): {
        "cols": ["account_id", "instrument_id", "position_direction", "total_quantity",
                 "available_quantity", "frozen_quantity", "open_price", "margin"],
        "enum": {"position_direction": "position_direction"},
        "fmt": {"total_quantity": "qty", "available_quantity": "qty", "frozen_quantity": "qty",
                "open_price": "price", "margin": "amount"},
        "fk": {"account_id": ("futures", "accounts.csv", "account_id"),
               "instrument_id": ("futures", "instruments.csv", "instrument_id")},
        "unique": ["account_id", "instrument_id", "position_direction"],
        "inv": "inv_position",
    },
    ("options", "instruments.csv"): {
        "cols": ["instrument_id", "exchange", "security_code", "security_name", "option_type",
                 "instrument_type", "underlying_code", "strike_price", "expiry_date",
                 "exercise_style", "contract_multiplier", "price_tick", "currency", "status"],
        "enum": {"exchange": "exchange", "option_type": "option_type",
                 "instrument_type": "instrument_type", "exercise_style": "exercise_style",
                 "currency": "currency", "status": "instrument_status"},
        "fmt": {"strike_price": "price", "contract_multiplier": "decimal", "price_tick": "price"},
        "unique": ["instrument_id"],
        "id_class": "instrument_id",
        "date": ["expiry_date"],
    },
    ("options", "accounts.csv"): {
        "cols": ["account_id", "account_name", "account_type", "market", "status"],
        "enum": {"account_type": "account_type", "market": "exchange", "status": "org_status"},
        "unique": ["account_id"],
        "id_class": "account_id",
    },
    ("options", "initial_balances.csv"): {
        "cols": ["account_id", "currency", "total_balance", "available_balance", "frozen_balance"],
        "enum": {"currency": "currency"},
        "fmt": {"total_balance": "amount", "available_balance": "amount", "frozen_balance": "amount"},
        "fk": {"account_id": ("options", "accounts.csv", "account_id")},
        "unique": ["account_id", "currency"],
        "inv": "inv_balance_stock",
    },
    ("options", "initial_positions.csv"): {
        "cols": ["account_id", "instrument_id", "position_direction", "total_quantity",
                 "available_quantity", "frozen_quantity", "premium_avg_cost"],
        "enum": {"position_direction": "position_direction"},
        "fmt": {"total_quantity": "qty", "available_quantity": "qty", "frozen_quantity": "qty",
                "premium_avg_cost": "price"},
        "fk": {"account_id": ("options", "accounts.csv", "account_id"),
               "instrument_id": ("options", "instruments.csv", "instrument_id")},
        "unique": ["account_id", "instrument_id", "position_direction"],
        "inv": "inv_position",
    },
}

# instrument_id 前缀与目录的对应（仅告警）
DIR_PREFIX = {"stock": "STK", "bond": "BND", "fund": "FND", "futures": "FUT", "options": "OPT"}

errors = []
warnings = []


def err(f, line, field, msg):
    errors.append(f"{f}:{line} 字段[{field}] {msg}")


def warn(f, line, field, msg):
    warnings.append(f"{f}:{line} 字段[{field}] {msg}")


def load_rows(rel):
    """读取一个 CSV（BOM 容错），返回 (rows, table) 或 (None, None)。"""
    path = ROOT / rel
    raw = path.read_bytes()
    if not raw.startswith(b"\xef\xbb\xbf"):
        err(rel, 0, "<编码>", "缺少 UTF-8 BOM（规范要求带 BOM，便于 Excel/WPS 直开）")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        err(rel, 0, "<编码>", "文件不是合法 UTF-8 编码（可能被 Excel 以 ANSI/GBK 保存）")
        return None
    return list(csv.DictReader(text.splitlines()))


def parse_date(v):
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


# 自洽约束 -------------------------------------------------------------
def inv_balance_stock(rel, r, line):
    t, a, f_ = (Decimal(r["total_balance"]), Decimal(r["available_balance"]),
                Decimal(r["frozen_balance"]))
    if a + f_ != t:
        err(rel, line, "-", f"资金自洽失败: available({a}) + frozen({f_}) != total({t})")


def inv_balance_futures(rel, r, line):
    t = Decimal(r["total_balance"])
    s = (Decimal(r["available_balance"]) + Decimal(r["frozen_balance"])
         + Decimal(r["margin_occupied"]))
    if s != t:
        err(rel, line, "-", f"期货资金自洽失败: available + frozen + margin_occupied({s}) != total({t})")


def inv_position(rel, r, line):
    t, a, f_ = (int(r["total_quantity"]), int(r["available_quantity"]), int(r["frozen_quantity"]))
    if a + f_ != t:
        err(rel, line, "-", f"持仓自洽失败: available({a}) + frozen({f_}) != total({t})")


INVARIANTS = {
    "inv_balance_stock": inv_balance_stock,
    "inv_balance_futures": inv_balance_futures,
    "inv_position": inv_position,
}


def main():
    dirs = sys.argv[1:]
    present = {(key[0]) for key in SCHEMAS}
    targets = sorted(dirs) if dirs else sorted(present)
    today = date.today()

    tables = {}   # (dir, file) -> rows（含 __line__）
    id_index = {}  # id_class -> value -> [(rel, line)]

    for target in targets:
        keys = [k for k in SCHEMAS if k[0] == target]
        if not keys:
            print(f"[跳过] {target}/：无已登记的校验规则或目录不存在")
            continue
        for key in sorted(keys):
            d, fname = key
            schema = SCHEMAS[key]
            rel = f"{d}/{fname}"
            if not (ROOT / rel).exists():
                err(rel, 0, "<文件>", "数据字典已登记该文件但文件不存在")
                continue
            rows = load_rows(rel)
            if rows is None:
                continue

            for i, r in enumerate(rows, start=2):
                r["__line__"] = i

            # 表头
            with open(ROOT / rel, encoding="utf-8-sig", newline="") as fh:
                header = next(csv.reader(fh), [])
            if header != schema["cols"]:
                err(rel, 1, "<表头>", f"列定义与数据字典不符，期望 {schema['cols']}，实际 {header}")

            # 必填
            required = schema.get("required", schema["cols"])
            for r in rows:
                for c in required:
                    if r.get(c, "") == "":
                        err(rel, r["__line__"], c, "必填字段为空")

            # 唯一键
            seen = {}
            for r in rows:
                k = tuple(r[c] for c in schema["unique"])
                if k in seen:
                    err(rel, r["__line__"], ",".join(schema["unique"]), f"唯一键重复: {k}")
                seen[k] = True

            # 枚举 / 格式 / 日期
            for r in rows:
                for col, enum_name in schema.get("enum", {}).items():
                    v = r[col]
                    if v and v not in ENUMS[enum_name]:
                        err(rel, r["__line__"], col, f"非法枚举值: {v}")
                for col, fmt_name in schema.get("fmt", {}).items():
                    v, pat = r[col], FORMATS.get(fmt_name)
                    if v and pat and not pat.match(v):
                        err(rel, r["__line__"], col, f"格式非法(应为 {fmt_name}): {v}")
                for col in schema.get("date", []):
                    v = r[col]
                    if v and parse_date(v) is None:
                        err(rel, r["__line__"], col, f"日期格式非法: {v}")
                # 自洽约束（字段格式非法时已单独报错，这里尽力执行）
                inv = schema.get("inv")
                if inv:
                    try:
                        INVARIANTS[inv](rel, r, r["__line__"])
                    except (KeyError, InvalidOperation, ValueError):
                        pass

            # 引用存在
            for r in rows:
                for col, (td, tf, tc) in schema.get("fk", {}).items():
                    target_key = (td, tf)
                    if target_key in tables:
                        valid = {row[tc] for row in tables[target_key]}
                        if r[col] and r[col] not in valid:
                            err(rel, r["__line__"], col, f"引用不存在({td}/{tf}): {r[col]}")

            # 全局 ID 唯一
            idc = schema.get("id_class")
            if idc:
                for r in rows:
                    id_index.setdefault(idc, {}).setdefault(r[idc], []).append(
                        (rel, r["__line__"]))

            # 标的 ID 前缀与目录一致性（告警）
            if fname == "instruments.csv":
                want = DIR_PREFIX.get(d)
                for r in rows:
                    if want and not r["instrument_id"].startswith(want):
                        warn(rel, r["__line__"], "instrument_id",
                             f"ID 前缀建议为 {want}: {r['instrument_id']}")

            # 持仓标的非 ACTIVE → 告警；合约已过最后交易日/到期日 → 告警
            if fname == "initial_positions.csv":
                inst_tbl = tables.get((d, "instruments.csv"))
                acc_tbl = tables.get((d, "accounts.csv"))
                inst_by_id = {x["instrument_id"]: x for x in inst_tbl} if inst_tbl else {}
                acc_by_id = {x["account_id"]: x for x in acc_tbl} if acc_tbl else {}
                for r in rows:
                    inst = inst_by_id.get(r["instrument_id"])
                    acc = acc_by_id.get(r["account_id"])
                    if inst and inst["status"] != "ACTIVE":
                        warn(rel, r["__line__"], "instrument_id",
                             f"持仓标的状态非 ACTIVE({inst['status']}): {r['instrument_id']}")
                    if inst and acc and acc["market"] != inst["exchange"]:
                        err(rel, r["__line__"], "account_id/instrument_id",
                            f"账户市场({acc['market']})与标的交易所({inst['exchange']})不一致")
                    if d == "futures" and inst:
                        ltd = parse_date(inst.get("last_trade_date", ""))
                        if ltd and ltd < today:
                            warn(rel, r["__line__"], "instrument_id",
                                 f"持仓合约已过最后交易日({inst['last_trade_date']}): {r['instrument_id']}")
                    if d == "options" and inst:
                        exp = parse_date(inst.get("expiry_date", ""))
                        if exp and exp < today:
                            warn(rel, r["__line__"], "instrument_id",
                                 f"持仓期权已到期({inst['expiry_date']}): {r['instrument_id']}")

            tables[key] = rows
            print(f"[解析 OK] {rel}: {len(rows)} 行")

    # 跨目录全局 ID 唯一
    for idc, values in id_index.items():
        for value, locs in values.items():
            files = {rel for rel, _ in locs}
            if len(files) > 1:
                err(locs[0][0], locs[0][1], idc, f"全局唯一 ID 在多个文件出现: {value} -> {sorted(files)}")

    print()
    print(f"校验文件数: {len(tables)}    错误: {len(errors)}    告警: {len(warnings)}")
    for e in errors:
        print("  ERROR:", e)
    for w in warnings:
        print("  WARN :", w)
    if errors:
        print("\n结果: 校验失败 ❌")
        return 1
    print("\n结果: 校验通过 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
