"""命令行和桌面表单共用的输入格式转换。"""

import re
from datetime import datetime, timedelta

from ticketing.core import SQLITE_MAX, RuleError


def number(raw):
    """表单中的编号、人数等最终都要绑定为 SQLite 有符号整数。"""
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuleError("请输入整数。") from exc
    if not -SQLITE_MAX - 1 <= value <= SQLITE_MAX:
        raise RuleError("输入数值超出数据库可表示的整数范围。")
    return value


def cents(raw):
    """按普通十进制金额读取，直接拼成整数分，避免舍入。"""
    text = raw.strip()
    if not re.fullmatch(r"\+?(?:\d+(?:\.\d{0,2})?|\.\d{1,2})", text):
        raise RuleError("票价须为非负金额，最多两位小数。")
    yuan, _, fraction = text.partition(".")
    return number(yuan + fraction.ljust(2, "0"))


def timestamp(raw):
    """本地时间只接受 00 到 23 时，编辑窗口回填时可带秒。"""
    pattern = "%Y-%m-%d %H:%M"
    if raw.count(":") == 2:
        pattern += ":%S"
    try:
        value = datetime.strptime(raw.replace("T", " ", 1), pattern)
        return int(value.timestamp())
    except (ValueError, OverflowError, OSError) as exc:
        raise RuleError("请输入有效的本机日期和时间。") from exc


def day_bound(raw, *, include_day=False):
    """查询结束日也在区间内，因此上界为次日零时。"""
    if not raw:
        return None
    try:
        day = datetime.strptime(raw, "%Y-%m-%d")
        if include_day:
            day += timedelta(days=1)
        return int(day.timestamp())
    except (ValueError, OverflowError, OSError) as exc:
        raise RuleError(
            "请输入有效日期（YYYY-MM-DD），并检查日期范围。"
        ) from exc
