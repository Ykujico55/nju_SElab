"""命令行和桌面表单共用的输入格式转换。"""

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from ticketing.core import RuleError


def number(raw):
    try:
        return int(raw)
    except ValueError as exc:
        raise RuleError("请输入整数。") from exc


def cents(raw):
    try:
        value = Decimal(raw) * 100
    except InvalidOperation as exc:
        raise RuleError("请输入正确的票价。") from exc
    if not value.is_finite() or value < 0 or value != value.to_integral_value():
        raise RuleError("票价须为非负金额，最多两位小数。")
    return int(value)


def timestamp(raw):
    try:
        return int(datetime.fromisoformat(raw).timestamp())
    except ValueError as exc:
        raise RuleError("请输入有效的日期和时间。") from exc


def day_bound(raw, *, include_day=False):
    if not raw:
        return None
    try:
        day = datetime.strptime(raw, "%Y-%m-%d")
    except ValueError as exc:
        raise RuleError("日期格式应为 YYYY-MM-DD。") from exc
    if include_day:
        day += timedelta(days=1)
    return int(day.timestamp())
