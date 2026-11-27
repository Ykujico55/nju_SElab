"""组织认证材料的提交、补交与人工审核。"""

from ticketing.core import ADMIN, ORGANIZER, RuleError


def applications(desk):
    """管理员读取全部申请，组织者只读取本组织记录。"""
    actor = desk.require(ORGANIZER, ADMIN)
    sql = """
        SELECT a.*, u.label AS organization
        FROM applications a JOIN accounts u ON u.id = a.owner_id
    """
    if actor.role == ADMIN:
        return desk.rows(sql + " ORDER BY a.id DESC")
    return desk.rows(sql + " WHERE a.owner_id = ? ORDER BY a.id DESC", actor.id)


def is_certified(desk, user_id):
    """查询账号所代表的组织是否已通过认证。"""
    return (
        desk.db.execute(
            "SELECT 1 FROM applications WHERE owner_id = ? AND state = '已通过'",
            (user_id,),
        ).fetchone()
        is not None
    )


def apply(desk, materials):
    """提交组织证明，驳回后七天内沿用原申请编号。"""
    actor = desk.require(ORGANIZER)
    materials = materials.strip()
    if not materials:
        raise RuleError("请填写组织证明材料说明。")
    previous = applications(desk)
    if previous and previous[0]["state"] in ("待审核", "已通过"):
        raise RuleError("本组织已有待审或已通过的认证。")
    if previous and previous[0]["state"] == "已驳回":
        application_id = previous[0]["id"]
        desk.db.execute(
            "UPDATE applications SET materials = ?, state = '待审核',"
            " reason = '', decided_at = NULL WHERE id = ?",
            (materials, application_id),
        )
    else:
        cursor = desk.db.execute(
            "INSERT INTO applications (owner_id, state, materials)"
            " VALUES (?, '待审核', ?)",
            (actor.id, materials),
        )
        application_id = cursor.lastrowid
    desk.log("组织送审", f"申请 {application_id}，材料 {materials}")
    return application_id


def review(desk, application_id, approve, reason=""):
    """管理员确认材料或留下补交意见。"""
    desk.require(ADMIN)
    row = desk.one("SELECT * FROM applications WHERE id = ?", application_id)
    if row["state"] != "待审核":
        raise RuleError("只能审核待审申请。")
    reason = reason.strip()
    if not approve and not reason:
        raise RuleError("驳回时请填写原因。")
    state = "已通过" if approve else "已驳回"
    desk.db.execute(
        "UPDATE applications SET state = ?, reason = ?, decided_at = ?"
        " WHERE id = ?",
        (state, reason, desk.now, application_id),
    )
    desk.notify(row["owner_id"], f"组织认证{state}。{reason}")
    desk.log("组织审核", f"申请 {application_id} {state}。{reason}")
    return state
