"""账号角色、演示账号及金额和时间的表示。"""

from dataclasses import dataclass
from datetime import datetime

SQLITE_MAX = 2**63 - 1

PARTICIPANT = "参与者"
ORGANIZER = "组织者"
INSPECTOR = "检票人员"
ADMIN = "管理员"

DEMO_PASSWORD = "ticket-demo"
ACCOUNTS = (
    ("lin", "林同学", PARTICIPANT),
    ("chen", "陈同学", PARTICIPANT),
    ("zhou", "周同学", PARTICIPANT),
    ("xinghe_org", "星河创客社", ORGANIZER),
    ("qinglan_org", "青岚手作社", ORGANIZER),
    ("staff01", "一号检票员", INSPECTOR),
    ("admin", "平台管理员", ADMIN),
)


class RuleError(ValueError):
    """用户可根据提示调整操作的业务错误。"""


@dataclass(frozen=True)
class Account:
    """登录后保留账号在数据库中登记的身份。"""

    id: int
    username: str
    label: str
    role: str


def show_time(stamp):
    """用本机时区显示秒级业务时间。"""
    if stamp is None:
        return "—"
    return datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M:%S")


def money(cents):
    """将数据库中的整数分显示为两位小数。"""
    return f"{cents // 100}.{cents % 100:02d}"
