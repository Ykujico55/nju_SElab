"""检票授权、凭证核销和指定范围的管理取消。"""

from ticketing import bookings
from ticketing.core import INSPECTOR, RuleError, show_time


def inspectors(desk, event_id):
    """显示检票账号及其在本活动的授权情况。"""
    desk.manage(event_id, organizer_only=True)
    return desk.rows(
        "SELECT a.username, a.label, p.event_id IS NOT NULL AS granted"
        " FROM accounts a LEFT JOIN permissions p"
        " ON p.user_id = a.id AND p.event_id = ? WHERE a.role = ?"
        " ORDER BY a.id",
        event_id,
        INSPECTOR,
    )


def grant(desk, event_id, username, enabled=True):
    """组织者可给本活动增删检票授权。"""
    event = desk.manage(event_id, organizer_only=True)
    if event["cancelled"]:
        raise RuleError("活动已取消。")
    inspector = desk.one(
        "SELECT id FROM accounts WHERE username = ? AND role = ?",
        username,
        INSPECTOR,
    )
    if enabled:
        desk.db.execute(
            "INSERT OR IGNORE INTO permissions (event_id, user_id)"
            " VALUES (?, ?)",
            (event_id, inspector["id"]),
        )
    else:
        desk.db.execute(
            "DELETE FROM permissions WHERE event_id = ? AND user_id = ?",
            (event_id, inspector["id"]),
        )
    desk.log("检票授权" if enabled else "撤销授权", username, event_id)


def assignments(desk):
    """检票员只看到自己的授权活动和仍有效的场次。"""
    actor = desk.require(INSPECTOR)
    return desk.rows(
        "SELECT DISTINCT o.event_id, o.session_id, o.title, o.session_name,"
        " o.starts, o.ends FROM permissions p"
        " JOIN offers o ON o.event_id = p.event_id WHERE p.user_id = ?"
        " AND o.ends > ? AND o.version_state = '已发布'"
        " AND o.event_cancelled = '' AND o.session_cancelled = ''"
        " AND o.cancelled = '' ORDER BY o.starts, o.session_id",
        actor.id,
        desk.now,
    )


def check_in(desk, session_id, credential):
    """在指定场次验证已签发的凭证，成功时登记一次签到。"""
    actor = desk.require(INSPECTOR)
    session = desk.one(
        "SELECT s.*, v.event_id, e.cancelled AS event_cancelled"
        " FROM sessions s JOIN current_versions v ON v.id = s.version_id"
        " JOIN events e ON e.id = v.event_id WHERE s.id = ?",
        session_id,
    )
    allowed = desk.db.execute(
        "SELECT 1 FROM permissions WHERE event_id = ? AND user_id = ?",
        (session["event_id"], actor.id),
    ).fetchone()
    if not allowed:
        raise RuleError("未获该活动的检票授权。")
    if session["cancelled"] or session["event_cancelled"]:
        raise RuleError("活动或场次已取消。")
    if not session["starts"] <= desk.now < session["ends"]:
        raise RuleError("当前不在该场次的验票时间内。")
    order = desk.one(
        "SELECT b.*, t.name AS ticket_name, t.cancelled AS ticket_cancelled"
        " FROM bookings b JOIN tickets t ON t.id = b.ticket_id"
        " WHERE b.credential = ? AND t.session_id = ?",
        credential.strip().upper(),
        session_id,
    )
    if order["state"] == "已签到":
        raise RuleError(
            f"凭证已使用，首次核销于 {show_time(order['checked_at'])}。"
        )
    if order["state"] != "已报名" or order["ticket_cancelled"]:
        raise RuleError("凭证已失效。")
    desk.db.execute(
        "UPDATE bookings SET state = '已签到', checked_at = ? WHERE id = ?",
        (desk.now, order["id"]),
    )
    desk.log(
        "核销",
        f"报名 {order['id']}，{order['ticket_name']}",
        session["event_id"],
    )
    return order["ticket_name"]


def cancel_scope(desk, event_id, scope, object_id, reason):
    """在相应场次开始前，取消活动、场次或票种并逐笔处置报名。"""
    event = desk.manage(event_id)
    reason = reason.strip()
    if not reason:
        raise RuleError("请填写取消原因。")
    offers = desk.rows("SELECT * FROM offers WHERE event_id = ?", event_id)
    if scope == "活动":
        if object_id != event_id:
            raise RuleError("活动编号不符。")
        table = "events"
        already_closed = bool(event["cancelled"])
    elif scope == "场次":
        offers = [o for o in offers if o["session_id"] == object_id]
        table = "sessions"
        already_closed = bool(offers and offers[0]["session_cancelled"])
    elif scope == "票种":
        offers = [o for o in offers if o["id"] == object_id]
        table = "tickets"
        already_closed = bool(offers and offers[0]["cancelled"])
    else:
        raise RuleError("取消范围应为活动、场次或票种。")
    if not offers or offers[0]["version_state"] != "已发布":
        raise RuleError("该范围不属于本活动的已发布版本。")
    if already_closed:
        return 0
    if min(o["starts"] for o in offers) <= desk.now:
        raise RuleError("只能在所选范围内所有场次开始前取消。")
    desk.db.execute(
        f"UPDATE {table} SET cancelled = ? WHERE id = ?", (reason, object_id)
    )
    handled = 0
    for offer in offers:
        orders = desk.rows(
            "SELECT b.*, o.cents, o.event_id FROM bookings b JOIN offers o"
            " ON o.id = b.ticket_id WHERE b.ticket_id = ?"
            " AND b.state IN ('待支付', '已报名')",
            offer["id"],
        )
        for order in orders:
            bookings.close_order(desk, order, reason, personal=False)
            handled += 1
        queued = desk.rows(
            "SELECT user_id FROM waiting WHERE ticket_id = ?"
            " AND state = '排队中'",
            offer["id"],
        )
        for entry in queued:
            desk.notify(
                entry["user_id"], f"{offer['name']}候补已结束。{reason}"
            )
        desk.db.execute(
            "UPDATE waiting SET state = '已结束' WHERE ticket_id = ?"
            " AND state = '排队中'",
            (offer["id"],),
        )
    desk.log(
        "管理取消",
        f"{scope} {object_id}，处理 {handled} 笔。{reason}",
        event_id,
    )
    return handled
