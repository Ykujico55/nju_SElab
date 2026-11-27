"""容量分类、脱敏名单、个人消息与管理日志。"""

import csv
import io

from ticketing.core import ADMIN, ORGANIZER, PARTICIPANT, show_time

CSV_FIELDS = (
    "报名明细编号",
    "场次",
    "票种",
    "参与者账号",
    "姓名",
    "脱敏证件号",
    "报名状态",
    "报名时间",
    "核销时间",
)


def capacity(desk, event_id):
    """列出逐场总容量、未分配以及每种票的四类名额。"""
    desk.manage(event_id)
    sessions = desk.rows(
        "SELECT s.id, s.name, s.capacity,"
        " s.capacity - COALESCE(SUM(t.capacity), 0) AS unallocated"
        " FROM sessions s JOIN current_versions v ON v.id = s.version_id"
        " LEFT JOIN tickets t ON t.session_id = s.id WHERE v.event_id = ?"
        " GROUP BY s.id ORDER BY s.starts, s.id",
        event_id,
    )
    result = []
    for session in sessions:
        tickets = desk.rows(
            "SELECT * FROM offers WHERE session_id = ? ORDER BY id",
            session["id"],
        )
        result.append((session, tickets))
    return result


def roster(desk, event_id, session_id=None, ticket_id=None, state=""):
    """对一次查询取得的报名快照按固定九列生成 CSV 文本。"""
    desk.manage(event_id)
    conditions = ["o.event_id = ?"]
    params = [event_id]
    if session_id is not None:
        conditions.append("o.session_id = ?")
        params.append(session_id)
    if ticket_id is not None:
        conditions.append("o.id = ?")
        params.append(ticket_id)
    if state:
        conditions.append("b.state = ?")
        params.append(state)
    sql = (
        """
        SELECT b.*, o.session_name, o.name AS ticket_name, a.username
        FROM bookings b JOIN offers o ON o.id = b.ticket_id
        JOIN accounts a ON a.id = b.user_id WHERE
    """
        + " AND ".join(conditions)
        + " ORDER BY b.id"
    )
    records = desk.rows(sql, *params)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(CSV_FIELDS)
    for row in records:
        masked = "*" * 14 + row["last_four"] if row["last_four"] else ""
        writer.writerow(
            (
                row["id"],
                row["session_name"],
                row["ticket_name"],
                row["username"],
                row["name"],
                masked,
                row["state"],
                show_time(row["created_at"]),
                show_time(row["checked_at"]) if row["checked_at"] else "",
            )
        )
    desk.log("导出名单", f"共 {len(records)} 条", event_id)
    return output.getvalue()


def messages(desk):
    """读取本账号收到的业务消息。"""
    actor = desk.require(PARTICIPANT, ORGANIZER, ADMIN)
    return desk.rows(
        "SELECT * FROM messages WHERE user_id = ? ORDER BY id DESC", actor.id
    )


def audit(desk, event_id=None, username="", action=""):
    """组织者查看本组织活动和自己的日志，管理员可按条件查询。"""
    actor = desk.require(ORGANIZER, ADMIN)
    conditions = ["1 = 1"]
    params = []
    if event_id is not None:
        desk.manage(event_id)
        conditions.append("l.event_id = ?")
        params.append(event_id)
    if actor.role == ORGANIZER:
        conditions.append("(e.owner_id = ? OR l.username = ?)")
        params.extend([actor.id, actor.username])
    if username:
        conditions.append("l.username = ?")
        params.append(username)
    if action:
        conditions.append("l.action = ?")
        params.append(action)
    return desk.rows(
        "SELECT l.* FROM audit l LEFT JOIN events e ON e.id = l.event_id"
        " WHERE " + " AND ".join(conditions) + " ORDER BY l.id DESC",
        *params,
    )
