"""报名、模拟收退款、个人票夹与候补递补。"""

import hashlib
import re
import secrets
from typing import NamedTuple

from ticketing.core import PARTICIPANT, RuleError, money

NORMAL_WINDOW = 15 * 60
WAITING_WINDOW = 5 * 60
FREEZE = 120


class Identity(NamedTuple):
    """同证限购使用摘要，导出时只需要后四位。"""

    name: str
    document_hash: str
    last_four: str


def identity_for(offer, name, document):
    """实名活动收集姓名和证件号，普通活动清空这两个输入。"""
    if not offer["named"]:
        return Identity("", "", "")
    document = document.strip().upper()
    if not name.strip() or not re.fullmatch(r"[0-9]{17}[0-9X]", document):
        raise RuleError("实名票须填写姓名和十八位证件号，末位可为 X。")
    digest = hashlib.sha256(document.encode()).hexdigest()
    return Identity(name.strip(), digest, document[-4:])


def offer_for(desk, ticket_id):
    """取得当前版本的票种、场次、活动与可分配名额。"""
    return desk.one("SELECT * FROM offers WHERE id = ?", ticket_id)


def require_open(desk, offer):
    """报名和候补使用相同的开售与截止口径。"""
    if (
        offer["version_state"] != "已发布"
        or offer["event_cancelled"]
        or offer["session_cancelled"]
        or offer["cancelled"]
    ):
        raise RuleError("该票种已停止报名。")
    if not offer["opens"] <= desk.now < offer["closes"]:
        raise RuleError("当前不在报名时间内。")


def limit_reached(desk, offer, user_id, document_hash):
    """同场次跨票种分别统计账号及实名证件的有效报名数。"""
    counts = desk.one(
        "SELECT COUNT(CASE WHEN b.user_id = ? THEN 1 END) AS by_user,"
        " COUNT(CASE WHEN b.document_hash = ? AND ? != '' THEN 1 END)"
        " AS by_document FROM bookings b JOIN tickets t ON t.id = b.ticket_id"
        " WHERE t.session_id = ? AND b.state NOT IN ('已取消', '已退款')",
        user_id,
        document_hash,
        document_hash,
        offer["session_id"],
    )
    return (
        max(counts["by_user"], counts["by_document"]) >= offer["person_limit"]
    )


def _issue(desk, booking_id):
    credential = secrets.token_hex(8).upper()
    desk.db.execute(
        "UPDATE bookings SET state = '已报名', credential = ? WHERE id = ?",
        (credential, booking_id),
    )


def _allocate(desk, offer, user_id, identity, window, request_key=None):
    """已完成资格和库存检查后，为普通报名或递补分配同一种名额。"""
    paid_ticket = offer["cents"] > 0
    deadline = min(desk.now + window, offer["closes"]) if paid_ticket else None
    state = "待支付" if paid_ticket else "已报名"
    cursor = desk.db.execute(
        "INSERT INTO bookings (user_id, ticket_id, name, document_hash,"
        " last_four, state, created_at, deadline, request_key)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            user_id,
            offer["id"],
            *identity,
            state,
            desk.now,
            deadline,
            request_key,
        ),
    )
    booking_id = cursor.lastrowid
    if not paid_ticket:
        _issue(desk, booking_id)
    return booking_id


def register(desk, ticket_id, name="", document="", request_key=None):
    """普通报名分配一个名额，可用请求编号重取同一条报名。"""
    actor = desk.require(PARTICIPANT)
    offer = offer_for(desk, ticket_id)
    identity = identity_for(offer, name, document)
    if request_key:
        prior = desk.db.execute(
            "SELECT * FROM bookings WHERE user_id = ? AND request_key = ?",
            (actor.id, request_key),
        ).fetchone()
        if prior:
            if (
                prior["ticket_id"] != ticket_id
                or prior["name"] != identity.name
                or prior["document_hash"] != identity.document_hash
            ):
                raise RuleError("同一请求编号不能使用不同的报名参数。")
            return prior["id"]
    require_open(desk, offer)
    if limit_reached(desk, offer, actor.id, identity.document_hash):
        raise RuleError("已达到本场次的个人限购数量。")
    if offer["remaining"] <= 0:
        raise RuleError("该票种已售罄，可主动加入候补。")
    booking_id = _allocate(
        desk, offer, actor.id, identity, NORMAL_WINDOW, request_key or None
    )
    desk.log("报名", f"报名 {booking_id}，{offer['name']}", offer["event_id"])
    return booking_id


def owned(desk, booking_id):
    """读取本人的报名与场次信息。"""
    actor = desk.require(PARTICIPANT)
    return desk.one(
        "SELECT b.*, o.title, o.name AS ticket_name, o.session_name,"
        " o.closes, o.cents, o.event_id FROM bookings b"
        " JOIN offers o ON o.id = b.ticket_id WHERE b.id = ? AND b.user_id = ?",
        booking_id,
        actor.id,
    )


def wallet(desk):
    """按报名时间倒序展示当前账号的全部票。"""
    actor = desk.require(PARTICIPANT)
    return desk.rows(
        "SELECT b.*, o.title, o.name AS ticket_name, o.session_name, o.cents"
        " FROM bookings b JOIN offers o ON o.id = b.ticket_id"
        " WHERE b.user_id = ? ORDER BY b.id DESC",
        actor.id,
    )


def pay(desk, booking_id):
    """在截止前同步模拟付款并签发唯一凭证。"""
    order = owned(desk, booking_id)
    if order["state"] == "已报名" and order["cents"] > 0:
        return order["credential"]
    if order["deadline"] is not None and desk.now >= order["deadline"]:
        raise RuleError("付款资格已过期，未扣款。")
    if order["state"] != "待支付":
        raise RuleError("只有待支付的报名可以付款。")
    desk.db.execute(
        "INSERT INTO payments (booking_id, kind, cents, created_at)"
        " VALUES (?, '付款', ?, ?)",
        (booking_id, order["cents"], desk.now),
    )
    _issue(desk, booking_id)
    desk.log(
        "模拟付款",
        f"报名 {booking_id}，{money(order['cents'])} 元",
        order["event_id"],
    )
    return owned(desk, booking_id)["credential"]


def transactions(desk, booking_id):
    """参与者可以核对一笔报名产生的收款和退款。"""
    owned(desk, booking_id)
    return desk.rows(
        "SELECT * FROM payments WHERE booking_id = ? ORDER BY id", booking_id
    )


def close_order(desk, order, reason, *, personal):
    """退回已付款项。个人已出票名额从退回时开始冻结。"""
    issued = order["state"] == "已报名"
    refund = issued and order["cents"] > 0
    state = "已退款" if refund else "已取消"
    if refund:
        desk.db.execute(
            "INSERT INTO payments (booking_id, kind, cents, created_at)"
            " VALUES (?, '退款', ?, ?)",
            (order["id"], order["cents"], desk.now),
        )
    frozen_until = desk.now + FREEZE if personal and issued else None
    desk.db.execute(
        "UPDATE bookings SET state = ?, frozen_until = ? WHERE id = ?",
        (state, frozen_until, order["id"]),
    )
    desk.notify(order["user_id"], f"报名 {order['id']} {state}。{reason}")
    desk.log(state, f"报名 {order['id']}。{reason}", order["event_id"])
    return state


def cancel(desk, booking_id):
    """取消本人未付款或未签到且未截止的票。"""
    order = owned(desk, booking_id)
    if order["state"] in ("已取消", "已退款"):
        return order["state"]
    if (
        order["state"] not in ("待支付", "已报名")
        or desk.now >= order["closes"]
    ):
        raise RuleError("只能在报名截止前退回未使用的票。")
    state = close_order(desk, order, "本人退票", personal=True)
    if order["state"] == "待支付":
        promote(desk)
    return state


def join_waiting(desk, ticket_id, name="", document=""):
    """售罄后主动排队。有效候补在同一票种下按账号及证件去重。"""
    actor = desk.require(PARTICIPANT)
    offer = offer_for(desk, ticket_id)
    require_open(desk, offer)
    identity = identity_for(offer, name, document)
    if offer["remaining"] > 0:
        raise RuleError("该票种仍有余票，可以直接报名。")
    if limit_reached(desk, offer, actor.id, identity.document_hash):
        raise RuleError("已达到本场次的个人限购数量。")
    duplicate = desk.db.execute(
        "SELECT id FROM waiting WHERE ticket_id = ? AND state = '排队中'"
        " AND (user_id = ? OR (document_hash != '' AND document_hash = ?))",
        (ticket_id, actor.id, identity.document_hash),
    ).fetchone()
    if duplicate:
        raise RuleError("该账号或证件已在本票种的候补队列中。")
    cursor = desk.db.execute(
        "INSERT INTO waiting (user_id, ticket_id, name, document_hash,"
        " last_four, state, created_at) VALUES (?, ?, ?, ?, ?, '排队中', ?)",
        (actor.id, ticket_id, *identity, desk.now),
    )
    desk.log("加入候补", f"候补 {cursor.lastrowid}", offer["event_id"])
    return cursor.lastrowid


def my_waiting(desk):
    """返回本人的当前候补、历史结果与有效队列位置。"""
    actor = desk.require(PARTICIPANT)
    return desk.rows(
        "SELECT w.*, o.title, o.session_name, o.name AS ticket_name,"
        " (SELECT COUNT(*) FROM waiting earlier"
        " WHERE earlier.ticket_id = w.ticket_id AND earlier.state = '排队中'"
        " AND (earlier.created_at, earlier.id) <= (w.created_at, w.id))"
        " AS position FROM waiting w JOIN offers o ON o.id = w.ticket_id"
        " WHERE w.user_id = ? ORDER BY w.id DESC",
        actor.id,
    )


def leave_waiting(desk, waiting_id):
    """参与者退出自己尚在排队的候补。"""
    actor = desk.require(PARTICIPANT)
    row = desk.one(
        "SELECT w.*, o.event_id FROM waiting w JOIN offers o"
        " ON o.id = w.ticket_id WHERE w.id = ? AND w.user_id = ?",
        waiting_id,
        actor.id,
    )
    if row["state"] != "排队中":
        raise RuleError("该候补已结束。")
    desk.db.execute(
        "UPDATE waiting SET state = '已退出' WHERE id = ?", (waiting_id,)
    )
    desk.log("退出候补", f"候补 {waiting_id}", row["event_id"])


def promote(desk):
    """按加入时间和编号递补，有名额时重新检查个人限购。"""
    queue = desk.rows(
        "SELECT w.* FROM waiting w JOIN offers o ON o.id = w.ticket_id"
        " WHERE w.state = '排队中' AND o.remaining > 0"
        " AND o.version_state = '已发布' AND o.event_cancelled = ''"
        " AND o.session_cancelled = '' AND o.cancelled = ''"
        " AND o.opens <= ? AND ? < o.closes ORDER BY w.created_at, w.id",
        desk.now,
        desk.now,
    )
    for entry in queue:
        offer = offer_for(desk, entry["ticket_id"])
        if offer["remaining"] <= 0:
            continue
        identity = Identity(
            entry["name"], entry["document_hash"], entry["last_four"]
        )
        if limit_reached(desk, offer, entry["user_id"], identity.document_hash):
            desk.db.execute(
                "UPDATE waiting SET state = '已失效' WHERE id = ?",
                (entry["id"],),
            )
            desk.notify(entry["user_id"], "递补时已达场次限购，候补结束。")
            continue
        booking_id = _allocate(
            desk, offer, entry["user_id"], identity, WAITING_WINDOW
        )
        desk.db.execute(
            "UPDATE waiting SET state = '已递补', booking_id = ? WHERE id = ?",
            (booking_id, entry["id"]),
        )
        result = "请在票夹查看付款期限" if offer["cents"] else "免费票已签发"
        desk.notify(
            entry["user_id"], f"候补递补为报名 {booking_id}，{result}。"
        )
        desk.log(
            "候补递补",
            f"候补 {entry['id']} → 报名 {booking_id}",
            offer["event_id"],
            system=True,
        )


def refresh(desk):
    """每次操作前结算超时、解冻、候补截止和场次缺席。"""
    expired = desk.rows(
        "SELECT b.id, b.user_id, o.event_id FROM bookings b"
        " JOIN offers o ON o.id = b.ticket_id"
        " WHERE b.state = '待支付' AND b.deadline <= ?",
        desk.now,
    )
    for order in expired:
        desk.db.execute(
            "UPDATE bookings SET state = '已取消' WHERE id = ?", (order["id"],)
        )
        desk.notify(order["user_id"], f"报名 {order['id']} 付款超时，已取消。")
        desk.log(
            "付款超时", f"报名 {order['id']}", order["event_id"], system=True
        )
    desk.db.execute(
        "UPDATE bookings SET frozen_until = NULL WHERE frozen_until <= ?",
        (desk.now,),
    )
    desk.db.execute(
        "UPDATE bookings SET state = '已过期' WHERE state = '已报名'"
        " AND ticket_id IN (SELECT id FROM offers WHERE ends <= ?)",
        (desk.now,),
    )
    desk.db.execute(
        "UPDATE waiting SET state = '已结束' WHERE state = '排队中'"
        " AND ticket_id IN (SELECT id FROM offers WHERE closes <= ?)",
        (desk.now,),
    )
    promote(desk)
