"""组织者、管理员与检票人员的终端入口。"""

from pathlib import Path

from ticketing import catalog, editor, operations, organizations, reports
from ticketing.console import ask, integer, menu, show_plan, yes
from ticketing.core import ADMIN, INSPECTOR, RuleError, show_time
from ticketing.participant import inbox


def list_applications(desk):
    """列出组织材料及审核结果。"""
    rows = desk.run(organizations.applications)
    if not rows:
        print("暂无组织认证申请。")
    for row in rows:
        print(f"申请 {row['id']}  {row['organization']}  {row['state']}")
        print(f"  材料：{row['materials']}")
        if row["reason"]:
            print(f"  意见：{row['reason']}")


def certify(desk):
    """组织者查看现有申请后提交或补交证明。"""
    list_applications(desk)
    if yes("提交认证材料"):
        materials = ask("材料说明")
        application_id = desk.run(organizations.apply, materials)
        print(f"申请 {application_id} 已送审。")


def review_organization(desk):
    """管理员审核待处理的组织申请。"""
    list_applications(desk)
    application_id = integer("待审核申请编号")
    approve = yes("通过组织认证")
    reason = "" if approve else ask("驳回原因")
    state = desk.run(organizations.review, application_id, approve, reason)
    print(f"申请 {application_id} {state}。")


def list_events(desk):
    """工作台展示活动编号、版本编号、发布状态与审核意见。"""
    rows = desk.run(catalog.managed)
    if not rows:
        print("暂无可管理的活动。")
    for row in rows:
        state = "已取消" if row["cancelled"] else row["state"]
        print(
            f"活动 {row['event_id']}  {row['title']}  {row['organization']}"
            f"  v{row['number']}（版本记录 {row['id']}）  {state}"
        )
        if row["reason"] or row["cancelled"]:
            print(f"  原因：{row['cancelled'] or row['reason']}")
    return rows


def versions(desk):
    """查看版本历史，再选择是否阅读完整配置。"""
    event_id = integer("活动编号")
    for row in desk.run(catalog.history, event_id):
        print(
            f"版本记录 {row['id']}  v{row['number']}  {row['title']}"
            f"  {row['state']}  {row['reason']}"
        )
    version_id = integer("查看版本记录编号（留空返回）", optional=True)
    if version_id is not None:
        show_plan(desk.run(catalog.review_details, event_id, version_id))


def submit(desk):
    """组织者选定一个草稿送审。"""
    event_id = integer("活动编号")
    version_id = desk.run(catalog.submit, event_id)
    print(f"提交成功，待审核版本记录编号 {version_id}。")


def withdraw(desk):
    """撤回尚未审核的配置。"""
    event_id = integer("活动编号")
    desk.run(catalog.withdraw, event_id)
    print("已撤回，可以继续修订。")


def review_event(desk):
    """展示待审版本的两层配置，决定只应用于所选版本。"""
    rows = list_events(desk)
    pending = {row["event_id"]: row for row in rows if row["state"] == "待审核"}
    if not pending:
        print("暂无待审活动。")
        return
    event_id = integer("待审活动编号")
    if event_id not in pending:
        raise RuleError("该活动没有待审版本。")
    version_id = pending[event_id]["id"]
    show_plan(desk.run(catalog.review_details, event_id, version_id))
    approve = yes("通过并发布该版本")
    reason = "" if approve else ask("驳回原因")
    state = desk.run(catalog.review, event_id, version_id, approve, reason)
    print(f"活动 {event_id} {state}。")


def authorizations(desk):
    """显示并调整本活动的检票授权。"""
    event_id = integer("活动编号")
    for row in desk.run(operations.inspectors, event_id):
        state = "已授权" if row["granted"] else "未授权"
        print(f"{row['username']}  {row['label']}  {state}")
    username = ask("待调整的检票账号（留空返回）")
    if username:
        enabled = yes("授予授权（n 为撤销）", True)
        desk.run(operations.grant, event_id, username, enabled)
        print("检票授权已更新。")


def statistics(desk, event_id=None):
    """逐场展示未分配容量和各票种库存分类。"""
    if event_id is None:
        event_id = integer("活动编号")
    for session, tickets in desk.run(reports.capacity, event_id):
        print(
            f"场次 {session['id']}  {session['name']}  容量 {session['capacity']}"
            f"  未分配 {session['unallocated']}"
        )
        for row in tickets:
            print(
                f"  票种 {row['id']} {row['name']}  总数 {row['capacity']}"
                f" = 剩余 {row['remaining']} + 预占 {row['held']}"
                f" + 已报名占用 {row['occupied']} + 冻结 {row['frozen']}"
            )
            print(f"    其中签到 {row['checked']}，缺席 {row['absent']}")


def export(desk):
    """获取当前快照。只有通过权限检查才会创建文件。"""
    event_id = integer("活动编号")
    session_id = integer("按场次编号筛选（可留空）", optional=True)
    ticket_id = integer("按票种编号筛选（可留空）", optional=True)
    state = ask("按报名状态筛选（可留空）")
    content = desk.run(reports.roster, event_id, session_id, ticket_id, state)
    path = Path(ask("导出路径", f"活动{event_id}名单.csv"))
    if path.exists() and not yes(f"覆盖 {path.name}"):
        return
    try:
        with path.open("w", encoding="utf-8-sig", newline="") as output:
            output.write(content)
    except OSError as exc:
        raise RuleError(f"无法写入文件：{exc}") from exc
    print(f"已导出 {path.resolve()}")


def cancellation(desk):
    """选定活动、场次或票种后再次确认取消范围。"""
    event_id = integer("活动编号")
    statistics(desk, event_id)
    scope = ask("取消范围（活动/场次/票种）", "活动")
    object_id = event_id if scope == "活动" else integer(f"{scope}编号")
    reason = ask("取消原因")
    if yes(f"确认取消{scope} {object_id} 并处理相关报名"):
        count = desk.run(
            operations.cancel_scope, event_id, scope, object_id, reason
        )
        print(f"取消已完成，本次处理 {count} 笔报名。")


def logs(desk):
    """按账号、活动编号与动作组合查询。"""
    event_id = integer("活动编号（可留空）", optional=True)
    username = ask("账号（可留空）")
    action = ask("动作（可留空）")
    rows = desk.run(reports.audit, event_id, username, action)
    if not rows:
        print("没有匹配的操作日志。")
    for row in rows:
        print(
            f"{show_time(row['created_at'])}  {row['username']}"
            f"  {row['action']}  {row['detail']}"
        )


def assignments(desk):
    """显示检票员可使用的场次编号和验票时间。"""
    rows = desk.run(operations.assignments)
    if not rows:
        print("暂无获授权且未结束的场次。")
    for row in rows:
        print(
            f"场次 {row['session_id']}  {row['title']} / {row['session_name']}"
            f"  {show_time(row['starts'])} 至 {show_time(row['ends'])}"
        )


def scan(desk):
    """从票夹复制凭证编号到此处核销。"""
    session_id = integer("场次编号")
    credential = ask("入场凭证")
    ticket_name = desk.run(operations.check_in, session_id, credential)
    print(f"核销成功：{ticket_name}。")


def workspace(desk):
    """按当前账号的固定身份展示菜单。"""
    role = desk.actor.role
    title = f"{desk.actor.label} · {role}"
    if role == INSPECTOR:
        assignments(desk)
        menu(
            title,
            [
                ("查看授权场次", lambda: assignments(desk)),
                ("输入凭证验票", lambda: scan(desk)),
            ],
            back="退出账号",
        )
        return
    if role == ADMIN:
        actions = [
            ("审核组织认证", lambda: review_organization(desk)),
            ("审核活动版本", lambda: review_event(desk)),
        ]
    else:
        actions = [
            ("组织认证与补交", lambda: certify(desk)),
            ("创建活动草稿", lambda: editor.compose(desk)),
            ("修订活动", lambda: editor.compose(desk, integer("活动编号"))),
            ("提交当前版本", lambda: submit(desk)),
            ("撤回待审版本", lambda: withdraw(desk)),
            ("授权或撤销检票员", lambda: authorizations(desk)),
            ("我的消息", lambda: inbox(desk)),
        ]
    actions.extend(
        [
            ("管理活动列表", lambda: list_events(desk)),
            ("版本历史与配置", lambda: versions(desk)),
            ("容量、签到与缺席统计", lambda: statistics(desk)),
            ("导出脱敏名单 CSV", lambda: export(desk)),
            ("按范围取消活动", lambda: cancellation(desk)),
            ("操作日志", lambda: logs(desk)),
        ]
    )
    menu(title, actions, back="退出账号")
