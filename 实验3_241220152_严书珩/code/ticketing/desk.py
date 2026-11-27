"""本地数据库、固定账号和各角色共用的操作入口。"""

import hashlib
import hmac
import importlib.resources
import secrets
import sqlite3
import time

from ticketing import bookings
from ticketing.core import (
    ACCOUNTS,
    ADMIN,
    DEMO_PASSWORD,
    ORGANIZER,
    Account,
    RuleError,
)


def password_hash(password, salt):
    """计算本地演示账号的口令摘要。"""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)


class Desk:
    """一个命令行会话，拥有一个数据库连接和一个当前登录账号。"""

    def __init__(self, path, clock=time.time):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.clock = clock
        self.now = int(clock())
        self.actor = None
        schema = importlib.resources.files("ticketing").joinpath("schema.sql")
        self.db.executescript(schema.read_text(encoding="utf-8"))
        self.is_new = not self.db.execute("SELECT 1 FROM accounts").fetchone()
        if self.is_new:
            with self.db:
                for username, label, role in ACCOUNTS:
                    salt = secrets.token_bytes(16)
                    self.db.execute(
                        "INSERT INTO accounts"
                        " (username, label, role, salt, password_hash)"
                        " VALUES (?, ?, ?, ?, ?)",
                        (
                            username,
                            label,
                            role,
                            salt,
                            password_hash(DEMO_PASSWORD, salt),
                        ),
                    )

    def close(self):
        """释放数据库文件。"""
        self.db.close()

    def login(self, username, password):
        """登录一个已有账号，角色取自账号记录。"""
        row = self.db.execute(
            "SELECT * FROM accounts WHERE username = ?", (username,)
        ).fetchone()
        if not row or not hmac.compare_digest(
            password_hash(password, row["salt"]), row["password_hash"]
        ):
            raise RuleError("账号或口令错误。")
        self.actor = Account(
            row["id"], row["username"], row["label"], row["role"]
        )
        return self.actor

    def logout(self):
        """返回匿名查询入口。"""
        self.actor = None

    def require(self, *roles):
        """检查当前角色并返回操作者。"""
        if not self.actor or self.actor.role not in roles:
            raise RuleError("当前账号没有此操作权限。")
        return self.actor

    def one(self, sql, *params):
        """读取一个指定对象，找不到时给出可读提示。"""
        row = self.db.execute(sql, params).fetchone()
        if row is None:
            raise RuleError("没有找到指定记录，请核对编号。")
        return row

    def rows(self, sql, *params):
        """读取查询结果的当前快照。"""
        return self.db.execute(sql, params).fetchall()

    def manage(self, event_id, *, organizer_only=False):
        """限制管理操作的角色及组织归属。"""
        if organizer_only:
            actor = self.require(ORGANIZER)
        else:
            actor = self.require(ORGANIZER, ADMIN)
        event = self.one("SELECT * FROM events WHERE id = ?", event_id)
        if actor.role == ORGANIZER and actor.id != event["owner_id"]:
            raise RuleError("只能管理本组织的活动。")
        return event

    def log(self, action, detail, event_id=None, *, system=False):
        """保存可供组织者或管理员核对的业务记录。"""
        user = "系统" if system or not self.actor else self.actor.username
        self.db.execute(
            "INSERT INTO audit (created_at, username, event_id, action,"
            " detail) VALUES (?, ?, ?, ?, ?)",
            (self.now, user, event_id, action, detail),
        )

    def notify(self, user_id, body):
        """将递补、退票等处理结果发送到个人消息列表。"""
        self.db.execute(
            "INSERT INTO messages (user_id, body, created_at) VALUES (?,?,?)",
            (user_id, body, self.now),
        )

    def run(self, operation, *args, **kwargs):
        """按当前时刻结算到期项，再在独立事务中执行业务操作。"""
        self.now = int(self.clock())
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self._refresh()
        try:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                return operation(self, *args, **kwargs)
        except RuleError as exc:
            with self.db:
                self.log("操作拒绝", f"{operation.__name__}：{exc}")
            raise

    def _refresh(self):
        # 到期结算先提交，即使随后付款被拒，过期的占额也已释放。
        bookings.refresh(self)
        self.db.execute(
            "UPDATE applications SET state = '已关闭'"
            " WHERE state = '已驳回' AND decided_at + 604800 <= ?",
            (self.now,),
        )
