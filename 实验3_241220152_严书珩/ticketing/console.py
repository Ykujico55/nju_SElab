"""各终端菜单共用的输入、日期、金额与活动详情显示。"""

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from ticketing import catalog
from ticketing.core import RuleError, money, show_time


def ask(label, default=""):
    """接受一行输入，回车保留提示中的当前值。"""
    suffix = f" [{default}]" if default != "" else ""
    answer = input(f"{label}{suffix} > ").strip()
    return answer or str(default)


def integer(label, default="", *, optional=False):
    """读取编号或整数数量。可选条件留空表示全部。"""
    value = ask(label, default)
    if not value and optional:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise RuleError("请输入整数。") from exc


def price(label, default=0):
    """读取元为单位的价格并转换为整数分。"""
    raw = ask(label, money(default))
    try:
        value = Decimal(raw) * 100
        if (
            not value.is_finite()
            or value < 0
            or value != value.to_integral_value()
        ):
            raise RuleError("票价须为非负金额，最多两位小数。")
        return int(value)
    except InvalidOperation as exc:
        raise RuleError("请输入正确的票价。") from exc


def timestamp(label, default=None):
    """读取本机时间。示例 2027-03-20 10:00。"""
    existing = show_time(default) if default is not None else ""
    raw = ask(f"{label} (YYYY-MM-DD HH:MM)", existing)
    try:
        return int(datetime.fromisoformat(raw).timestamp())
    except ValueError as exc:
        raise RuleError("请输入有效的日期和时间。") from exc


def date_bound(label, *, include_day=False):
    """查询结束日期包含当天，转换为次日零时的上界。"""
    raw = ask(label + " (YYYY-MM-DD，可留空)")
    if not raw:
        return None
    try:
        day = datetime.strptime(raw, "%Y-%m-%d")
    except ValueError as exc:
        raise RuleError("日期格式应为 YYYY-MM-DD。") from exc
    if include_day:
        day += timedelta(days=1)
    return int(day.timestamp())


def yes(label, default=False):
    """读入一个明确的是或否。"""
    raw = ask(label + " (y/n)", "y" if default else "n").lower()
    if raw not in ("y", "n"):
        raise RuleError("请输入 y 或 n。")
    return raw == "y"


def menu(title, actions, back="返回"):
    """展示当前身份的可选操作，并处理可纠正的输入错误。"""
    while True:
        print(f"\n{title}")
        for number, (label, _) in enumerate(actions, 1):
            print(f"  {number:2}. {label}")
        print(f"   0. {back}")
        try:
            choice = integer("选择")
            if choice == 0:
                return
            if choice < 1 or choice > len(actions):
                raise RuleError("没有这个选项。")
            actions[choice - 1][1]()
        except RuleError as exc:
            print(f"操作提示：{exc}")


def print_results(records):
    """展示每项活动的编号与最早匹配场次，供查看详情。"""
    if not records:
        print("没有符合条件的活动。")
        return
    for row in records:
        print(
            f"活动 {row['event_id']}  {row['title']}  |  {row['place']}"
            f"  |  {show_time(row['first_start'])}"
        )


def browse(desk):
    """在公开目录中按条件筛选，支持往后翻页。"""
    keyword = ask("关键词（可留空）")
    place = ask("地点（可留空）")
    start = date_bound("举办日期从")
    end = date_bound("举办日期至", include_day=True)
    open_only = yes("只看当前有余票且可报名的活动")
    page = 1
    while True:
        records = desk.run(
            catalog.search, keyword, place, start, end, open_only, page
        )
        print(f"第 {page} 页")
        print_results(records)
        if len(records) < catalog.PAGE_SIZE or not yes("继续查看下一页"):
            return
        page += 1


def print_offer(row, now):
    """显示一个票种在当前时刻是否有余票。"""
    if now < row["opens"]:
        sale = "未开售"
    elif now >= row["closes"]:
        sale = "已截止"
    elif row["remaining"] == 0:
        sale = "可候补"
    else:
        sale = "可报名"
    print(
        f"    票种 {row['id']}  {row['name']}  {money(row['cents'])} 元"
        f"  余 {row['remaining']}/{row['capacity']}  {sale}"
    )


def public_detail(desk, event_id=None):
    """按场次列出该活动的时间、限购和所有票种编号。"""
    if event_id is None:
        event_id = integer("活动编号")
    version, offers = desk.run(catalog.details, event_id)
    print(f"\n{version['title']}  |  {version['place']}")
    print(version["description"])
    print("实名报名" if version["named"] else "非实名报名")
    last_session = None
    for row in offers:
        if row["session_id"] != last_session:
            last_session = row["session_id"]
            print(
                f"  场次 {last_session}  {row['session_name']}"
                f"  每人限购 {row['person_limit']} 张"
            )
            print(
                f"    报名 {show_time(row['opens'])}"
                f" 至 {show_time(row['closes'])}"
            )
            print(
                f"    举办 {show_time(row['starts'])}"
                f" 至 {show_time(row['ends'])}"
            )
        print_offer(row, desk.now)


def show_plan(plan):
    """用场次和票种逐层展示组织者正在编辑或管理员正在审核的配置。"""
    print(f"{plan.title}  |  {plan.place}")
    print(f"简介：{plan.description}")
    print(f"举办证明：{plan.proof}")
    print("需要实名" if plan.named else "无需实名")
    if not plan.sessions:
        print("尚未配置场次。")
    for index, session in enumerate(plan.sessions, 1):
        print(
            f"  第 {index} 场 {session.name}  容量 {session.capacity}"
            f"  每人限购 {session.person_limit}"
        )
        print(
            f"    报名 {show_time(session.opens)} 至 {show_time(session.closes)}"
        )
        print(
            f"    举办 {show_time(session.starts)} 至 {show_time(session.ends)}"
        )
        for position, ticket in enumerate(session.tickets, 1):
            print(
                f"    {position}. {ticket.name}  {money(ticket.cents)} 元"
                f"  共 {ticket.capacity} 张"
            )
