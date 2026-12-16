"""活动配置、精确版本审核、公开检索与场次详情。"""

from dataclasses import dataclass, field

from ticketing import organizations
from ticketing.core import ADMIN, ORGANIZER, SQLITE_MAX, RuleError

DAY = 24 * 60 * 60
PAGE_SIZE = 20


@dataclass
class TicketPlan:
    """一个场次内的一种票，价格单位为分。"""

    name: str
    cents: int
    capacity: int


@dataclass
class SessionPlan:
    """报名窗口、举办时间及该场次所有可分配票种。"""

    name: str
    opens: int
    closes: int
    starts: int
    ends: int
    capacity: int
    person_limit: int = 1
    tickets: list[TicketPlan] = field(default_factory=list)


@dataclass
class EventPlan:
    """同一次审核涵盖的完整配置。"""

    title: str
    place: str
    description: str
    proof: str
    named: bool = False
    sessions: list[SessionPlan] = field(default_factory=list)


def _valid_integer(value, minimum=1):
    """名额和金额按整单位入库，布尔值也不能用作人数。"""
    return type(value) is int and minimum <= value <= SQLITE_MAX


def validate(plan):
    """保存草稿时检查已填写的字段、时间顺序和容量。"""
    if not plan.title.strip() or not plan.place.strip():
        raise RuleError("活动名称和地点不能为空。")
    for session in plan.sessions:
        if not session.name.strip():
            raise RuleError("场次名称不能为空。")
        if not session.opens < session.closes <= session.starts < session.ends:
            raise RuleError("需要满足 开售 < 截止 ≤ 开始 < 结束。")
        if not _valid_integer(session.capacity) or not _valid_integer(
            session.person_limit
        ):
            raise RuleError("场次容量和每人限购必须为正整数。")
        for ticket in session.tickets:
            if not ticket.name.strip():
                raise RuleError("票种名称不能为空。")
            if not _valid_integer(ticket.cents, 0) or not _valid_integer(
                ticket.capacity
            ):
                raise RuleError("票价须为非负整数分，票种容量须为正整数。")
        allocated = sum(ticket.capacity for ticket in session.tickets)
        if allocated > session.capacity:
            raise RuleError(
                f"{session.name}已分配 {allocated}，"
                f"超过场次容量 {session.capacity}。"
            )


def current(desk, event_id):
    """读取活动的最新版本。"""
    return desk.one(
        "SELECT * FROM current_versions WHERE event_id = ?", event_id
    )


def plan_for(desk, version_id):
    """将保存的一个版本读回为可编辑的配置。"""
    row = desk.one("SELECT * FROM versions WHERE id = ?", version_id)
    plan = EventPlan(
        row["title"],
        row["place"],
        row["description"],
        row["proof"],
        bool(row["named"]),
    )
    for session in desk.rows(
        "SELECT * FROM sessions WHERE version_id = ? ORDER BY id", version_id
    ):
        item = SessionPlan(
            session["name"],
            session["opens"],
            session["closes"],
            session["starts"],
            session["ends"],
            session["capacity"],
            session["person_limit"],
        )
        for ticket in desk.rows(
            "SELECT * FROM tickets WHERE session_id = ? ORDER BY id",
            session["id"],
        ):
            item.tickets.append(
                TicketPlan(ticket["name"], ticket["cents"], ticket["capacity"])
            )
        plan.sessions.append(item)
    return plan


def editable_plan(desk, event_id):
    """读取本组织可修订的版本，并保留版本编号供保存时核对。"""
    event = desk.manage(event_id, organizer_only=True)
    version = current(desk, event_id)
    if event["cancelled"]:
        raise RuleError("活动已取消。")
    if version["state"] == "待审核":
        raise RuleError("请先撤回待审版本。")
    if version["state"] == "已发布":
        first = desk.one(
            "SELECT MIN(opens) AS opens FROM sessions WHERE version_id = ?",
            version["id"],
        )
        if desk.now >= first["opens"]:
            raise RuleError("最早场次已开售，活动整版已锁定。")
    return version, plan_for(desk, version["id"])


def save(desk, plan, event_id=None, previous_version=None):
    """创建活动或保存修订稿。旧版场次、票种和审核意见保留。"""
    actor = desk.require(ORGANIZER)
    if not organizations.is_certified(desk, actor.id):
        raise RuleError("请先完成组织认证。")
    validate(plan)
    number = 1
    if event_id is None:
        cursor = desk.db.execute(
            "INSERT INTO events (owner_id) VALUES (?)", (actor.id,)
        )
        event_id = cursor.lastrowid
    else:
        version, _ = editable_plan(desk, event_id)
        if previous_version != version["id"]:
            raise RuleError("活动版本已更新，请重新读取。")
        number = version["number"] + 1
    cursor = desk.db.execute(
        "INSERT INTO versions (event_id, number, title, place, description,"
        " proof, named, state) VALUES (?, ?, ?, ?, ?, ?, ?, '草稿')",
        (
            event_id,
            number,
            plan.title.strip(),
            plan.place.strip(),
            plan.description.strip(),
            plan.proof.strip(),
            int(plan.named),
        ),
    )
    version_id = cursor.lastrowid
    for session in plan.sessions:
        cursor = desk.db.execute(
            "INSERT INTO sessions (version_id, name, opens, closes, starts,"
            " ends, capacity, person_limit) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                version_id,
                session.name.strip(),
                session.opens,
                session.closes,
                session.starts,
                session.ends,
                session.capacity,
                session.person_limit,
            ),
        )
        session_id = cursor.lastrowid
        desk.db.executemany(
            "INSERT INTO tickets (session_id, name, cents, capacity)"
            " VALUES (?, ?, ?, ?)",
            [
                (session_id, t.name.strip(), t.cents, t.capacity)
                for t in session.tickets
            ],
        )
    desk.log("保存草稿", f"{plan.title} v{number}", event_id)
    return event_id


def submit(desk, event_id):
    """核对完整材料与提前十四天的要求，再将当前版本送审。"""
    desk.manage(event_id, organizer_only=True)
    version = current(desk, event_id)
    if version["state"] != "草稿":
        raise RuleError("只能提交草稿。")
    plan = plan_for(desk, version["id"])
    if not plan.description or not plan.proof:
        raise RuleError("提交时需填写活动简介和举办证明。")
    if not plan.sessions or any(not s.tickets for s in plan.sessions):
        raise RuleError("请至少配置一场活动，每场至少配置一种票。")
    if min(s.starts for s in plan.sessions) < desk.now + 14 * DAY:
        raise RuleError("请在最早场次开始前至少十四天提交。")
    desk.db.execute(
        "UPDATE versions SET state = '待审核', submitted_at = ? WHERE id = ?",
        (desk.now, version["id"]),
    )
    desk.log("活动送审", f"v{version['number']}", event_id)
    return version["id"]


def withdraw(desk, event_id):
    """组织者可在审核前撤回当前版本。"""
    desk.manage(event_id, organizer_only=True)
    version = current(desk, event_id)
    if version["state"] != "待审核":
        raise RuleError("只能撤回待审版本。")
    desk.db.execute(
        "UPDATE versions SET state = '草稿' WHERE id = ?", (version["id"],)
    )
    desk.log("撤回送审", f"v{version['number']}", event_id)


def review(desk, event_id, version_id, approve, reason=""):
    """管理员对列表中选定的精确版本作出决定。"""
    desk.require(ADMIN)
    version = current(desk, event_id)
    if version["id"] != version_id or version["state"] != "待审核":
        raise RuleError("该版本已处理、撤回或被替换。")
    reason = reason.strip()
    if not approve and not reason:
        raise RuleError("驳回活动时请填写原因。")
    state = "已发布" if approve else "已驳回"
    desk.db.execute(
        "UPDATE versions SET state = ?, reason = ? WHERE id = ?",
        (state, reason, version_id),
    )
    owner = desk.one("SELECT owner_id FROM events WHERE id = ?", event_id)
    desk.notify(owner["owner_id"], f"{version['title']} {state}。{reason}")
    desk.log("活动审核", f"v{version['number']} {state}。{reason}", event_id)
    return state


def managed(desk):
    """列出本组织的活动或管理员可处理的全部活动。"""
    actor = desk.require(ORGANIZER, ADMIN)
    sql = """
        SELECT v.*, e.cancelled, a.label AS organization
        FROM current_versions v JOIN events e ON e.id = v.event_id
        JOIN accounts a ON a.id = e.owner_id
    """
    if actor.role == ORGANIZER:
        return desk.rows(
            sql + " WHERE e.owner_id = ? ORDER BY e.id DESC", actor.id
        )
    return desk.rows(sql + " ORDER BY e.id DESC")


def history(desk, event_id):
    """列出同一活动的各版本和对应意见。"""
    desk.manage(event_id)
    return desk.rows(
        "SELECT * FROM versions WHERE event_id = ? ORDER BY number", event_id
    )


def search(
    desk, keyword="", place="", start=None, end=None, open_only=False, page=1
):
    """按相同场次的条件筛选，按最近匹配场次排序后分页。"""
    if (
        not _valid_integer(page)
        or (page - 1) * PAGE_SIZE > SQLITE_MAX
        or (start is not None and end is not None and end <= start)
    ):
        raise RuleError("请检查日期区间和页码。")
    conditions = [
        "o.version_state = '已发布'",
        "o.event_cancelled = ''",
        "o.session_cancelled = ''",
        "o.cancelled = ''",
        "(instr(o.title, ?) > 0 OR instr(v.description, ?) > 0)",
        "instr(o.place, ?) > 0",
    ]
    params = [keyword, keyword, place]
    if start is not None:
        conditions.append("o.starts >= ?")
        params.append(start)
    if end is not None:
        conditions.append("o.starts < ?")
        params.append(end)
    if open_only:
        conditions.append("o.opens <= ? AND o.closes > ? AND o.remaining > 0")
        params.extend([desk.now, desk.now])
    sql = """
        SELECT o.event_id, o.title, o.place, MIN(o.starts) AS first_start
        FROM offers o JOIN current_versions v ON v.event_id = o.event_id
        WHERE
    """ + " AND ".join(conditions)
    return desk.rows(
        sql + " GROUP BY o.event_id ORDER BY first_start, o.event_id"
        " LIMIT ? OFFSET ?",
        *params,
        PAGE_SIZE,
        (page - 1) * PAGE_SIZE,
    )


def sale_status(offer, now):
    """公开列表中的票种按开售、截止和余量显示同一种状态。"""
    if now < offer["opens"]:
        return "未开售"
    if now >= offer["closes"]:
        return "已截止"
    return "可候补" if offer["remaining"] == 0 else "可报名"


def details(desk, event_id):
    """返回公开的活动版本和当前有效的全部场次票种。"""
    version = current(desk, event_id)
    rows = desk.rows(
        "SELECT * FROM offers WHERE event_id = ? AND version_state = '已发布'"
        " AND event_cancelled = '' AND session_cancelled = ''"
        " AND cancelled = '' ORDER BY starts, session_id, id",
        event_id,
    )
    if not rows:
        raise RuleError("没有可公开查看的活动。")
    return version, rows


def review_details(desk, event_id, version_id):
    """工作账号按归属查看待审或历史配置。"""
    desk.manage(event_id)
    desk.one(
        "SELECT id FROM versions WHERE event_id = ? AND id = ?",
        event_id,
        version_id,
    )
    return plan_for(desk, version_id)
