"""用独立内存库和固定业务时刻演示票务流程。"""

from datetime import datetime

from ticketing import bookings, catalog, example, operations, reports
from ticketing.core import DEMO_PASSWORD, RuleError, money, show_time
from ticketing.desk import Desk


def run():
    """运行双场次发布、退票递补、支付截止和签到的完整示例。"""
    sale = int(datetime(2027, 3, 1, 10).timestamp())
    now = sale - 20 * catalog.DAY
    desk = Desk(":memory:", clock=lambda: now)
    try:
        example.certify_organizer(desk)
        plan = example.workshop(sale)
        desk.login("xinghe_org", DEMO_PASSWORD)
        plan.proof = "下午场地证明"
        event_id = desk.run(catalog.save, plan)
        first = desk.run(catalog.submit, event_id)
        desk.login("admin", DEMO_PASSWORD)
        desk.run(catalog.review, event_id, first, False, "缺上午场地证明")
        desk.login("xinghe_org", DEMO_PASSWORD)
        old, revised = desk.run(catalog.editable_plan, event_id)
        revised.proof = "上午、下午场地证明齐全"
        desk.run(catalog.save, revised, event_id, old["id"])
        second = desk.run(catalog.submit, event_id)
        desk.login("admin", DEMO_PASSWORD)
        desk.run(catalog.review, event_id, second, True)
        desk.login("xinghe_org", DEMO_PASSWORD)
        desk.run(operations.grant, event_id, "staff01")
        print(f"活动 {event_id}：v1 驳回，补交证明后 v2 已发布。")

        now = sale
        try:
            desk.run(catalog.editable_plan, event_id)
        except RuleError as exc:
            print(f"上午开售：{exc}")
        _, offers = desk.run(catalog.details, event_id)
        free, paid, material = offers
        desk.login("lin", DEMO_PASSWORD)
        free_id = desk.run(bookings.register, free["id"])
        free_code = desk.run(bookings.owned, free_id)["credential"]
        print(f"免费报名 {free_id}：已报名，已签发凭证。")

        now = sale + 7 * catalog.DAY
        paid_id = desk.run(bookings.register, paid["id"])
        desk.run(bookings.pay, paid_id)
        print(f"付费报名 {paid_id}：已收 {money(paid['cents'])} 元。")
        desk.login("chen", DEMO_PASSWORD)
        queue_id = desk.run(bookings.join_waiting, paid["id"])
        desk.login("lin", DEMO_PASSWORD)
        state = desk.run(bookings.cancel, paid_id)
        print(f"报名 {paid_id} {state}，已全额退回，名额冻结 120 秒。")
        now += 119
        desk.login("chen", DEMO_PASSWORD)
        entry = desk.run(bookings.my_waiting)[0]
        print(f"第 119 秒：候补 {queue_id} {entry['state']}。")
        now += 1
        promoted = desk.run(bookings.my_waiting)[0]["booking_id"]
        order = desk.run(bookings.owned, promoted)
        print(
            f"第 120 秒：递补为报名 {promoted}，付款窗口"
            f" {int((order['deadline'] - now) / 60)} 分钟。"
        )
        desk.run(bookings.pay, promoted)
        desk.login("zhou", DEMO_PASSWORD)
        late = desk.run(bookings.register, material["id"])
        now = desk.run(bookings.owned, late)["deadline"]
        try:
            desk.run(bookings.pay, late)
        except RuleError as exc:
            print(f"到达普通付款截止：{exc}")
        records = desk.run(bookings.transactions, late)
        print(f"报名 {late} 的资金记录数：{len(records)}。")

        now = free["starts"]
        desk.login("staff01", DEMO_PASSWORD)
        desk.run(operations.check_in, free["session_id"], free_code)
        print(f"场次开始：报名 {free_id} 核销成功。")
        try:
            desk.run(operations.check_in, free["session_id"], free_code)
        except RuleError as exc:
            print(f"第二次验票：{exc}")
        now = paid["ends"]
        desk.login("xinghe_org", DEMO_PASSWORD)
        for session, tickets in desk.run(reports.capacity, event_id):
            for item in tickets:
                print(
                    f"{session['name']} / {item['name']}："
                    f"容量 {item['capacity']}，剩余 {item['remaining']}，"
                    f"签到 {item['checked']}，缺席 {item['absent']}。"
                )
        text = desk.run(reports.roster, event_id)
        print(f"名单快照：9 个字段，{len(text.splitlines()) - 1} 条报名。")
        print(f"演示结束时间：{show_time(now)}（模拟时钟）。")
    finally:
        desk.close()
