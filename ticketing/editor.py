"""组织者从草稿到送审使用的命令行表单。"""

from ticketing import catalog
from ticketing.console import (
    ask,
    integer,
    menu,
    price,
    show_plan,
    timestamp,
    yes,
)
from ticketing.core import RuleError


def pick(items, label):
    """把界面从一开始的序号转换成当前草稿内的位置。"""
    if not items:
        raise RuleError(f"当前没有{label}。")
    for number, item in enumerate(items, 1):
        print(f"{number}. {item.name}")
    number = integer(f"选择{label}序号")
    if not 1 <= number <= len(items):
        raise RuleError("序号超出范围。")
    return number - 1


def edit_ticket(previous=None):
    """一次读取票种名称、价格与容量。"""
    name = ask("票种名称", previous.name if previous else "")
    cents = price("票价（元）", previous.cents if previous else 0)
    capacity = integer("票种容量", previous.capacity if previous else "")
    return catalog.TicketPlan(name, cents, capacity)


def edit_session(previous=None):
    """录入报名期、举办期与限购，保留已有票种。"""
    name = ask("场次名称", previous.name if previous else "")
    opens = timestamp("开始报名", previous.opens if previous else None)
    closes = timestamp("报名截止", previous.closes if previous else None)
    starts = timestamp("场次开始", previous.starts if previous else None)
    ends = timestamp("场次结束", previous.ends if previous else None)
    capacity = integer("场次容量", previous.capacity if previous else "")
    limit = integer("每人限购", previous.person_limit if previous else 1)
    tickets = list(previous.tickets) if previous else []
    return catalog.SessionPlan(
        name, opens, closes, starts, ends, capacity, limit, tickets
    )


def edit_basics(plan):
    """回车可逐项保留版本中的原有内容。"""
    plan.title = ask("活动名称", plan.title)
    plan.place = ask("地点", plan.place)
    plan.description = ask("活动简介", plan.description)
    plan.proof = ask("举办证明或材料说明", plan.proof)
    plan.named = yes("需要实名报名", plan.named)


def configure_session(plan):
    """在一个选定场次中编辑时间、限购和票种。"""
    index = pick(plan.sessions, "场次")

    def update_session():
        plan.sessions[index] = edit_session(plan.sessions[index])

    def add_ticket():
        plan.sessions[index].tickets.append(edit_ticket())

    def update_ticket():
        tickets = plan.sessions[index].tickets
        position = pick(tickets, "票种")
        tickets[position] = edit_ticket(tickets[position])

    def remove_ticket():
        tickets = plan.sessions[index].tickets
        position = pick(tickets, "票种")
        if yes(f"从草稿移除 {tickets[position].name}"):
            tickets.pop(position)

    menu(
        "配置场次",
        [
            ("修改场次时间与容量", update_session),
            ("添加票种", add_ticket),
            ("修改已有票种", update_ticket),
            ("移除草稿中的票种", remove_ticket),
            ("预览完整活动", lambda: show_plan(plan)),
        ],
    )


def compose(desk, event_id=None):
    """编辑完整草稿，用户确认保存后一次性提交给业务层。"""
    previous_version = None
    if event_id is None:
        plan = catalog.EventPlan("", "", "", "")
        edit_basics(plan)
    else:
        version, plan = desk.run(catalog.editable_plan, event_id)
        previous_version = version["id"]
        show_plan(plan)

    def add_session():
        session = edit_session()
        if yes("现在添加首个票种", True):
            session.tickets.append(edit_ticket())
        plan.sessions.append(session)

    def remove_session():
        index = pick(plan.sessions, "场次")
        if yes(f"从草稿移除 {plan.sessions[index].name}"):
            plan.sessions.pop(index)

    actions = [
        ("修改活动基本信息", lambda: edit_basics(plan)),
        ("新增场次", add_session),
        ("编辑场次和票种", lambda: configure_session(plan)),
        ("移除草稿中的场次", remove_session),
        ("预览完整活动", lambda: show_plan(plan)),
    ]
    while True:
        menu("活动草稿", actions, back="结束编辑")
        if not yes("保存草稿", True):
            return
        try:
            saved = desk.run(catalog.save, plan, event_id, previous_version)
        except RuleError as exc:
            print(f"草稿未保存：{exc}")
            if yes("保留输入并继续修改", True):
                continue
            return
        print(f"已保存活动 {saved} 的新版本。")
        if yes("立即提交审核"):
            version_id = desk.run(catalog.submit, saved)
            print(f"已提交审核，版本记录编号 {version_id}。")
        return
