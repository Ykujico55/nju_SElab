"""参与者的报名、支付、候补与个人票夹入口。"""

from ticketing import bookings, catalog, reports
from ticketing.console import (
    ask,
    browse,
    integer,
    menu,
    print_results,
    public_detail,
    yes,
)
from ticketing.core import RuleError, money, show_time


def print_order(row, *, detail=False):
    """展示一条报名，只有可入场的报名展示凭证。"""
    print(
        f"报名 {row['id']}  {row['title']} / {row['session_name']}"
        f" / {row['ticket_name']}  {money(row['cents'])} 元  {row['state']}"
    )
    if row["state"] == "待支付":
        print(f"  付款截止 {show_time(row['deadline'])}")
    if row["state"] == "已报名":
        print(f"  入场凭证 {row['credential']}")
    if row["checked_at"]:
        print(f"  核销时间 {show_time(row['checked_at'])}")
    if detail:
        print(f"  报名时间 {show_time(row['created_at'])}")
        if row["last_four"]:
            print(f"  实名 {row['name']}，证件尾号 {row['last_four']}")


def show_wallet(desk):
    """展示所有个人报名及其当前状态。"""
    rows = desk.run(bookings.wallet)
    if not rows:
        print("票夹暂无报名。")
    for row in rows:
        print_order(row)


def order_detail(desk):
    """展示一笔报名以及可核对的模拟收退款。"""
    booking_id = integer("报名编号")
    row = desk.run(bookings.owned, booking_id)
    print_order(row, detail=True)
    transactions = desk.run(bookings.transactions, booking_id)
    if not transactions:
        print("暂无资金记录。")
    for item in transactions:
        print(
            f"  交易 {item['id']}  {item['kind']}"
            f"  {money(item['cents'])} 元  {show_time(item['created_at'])}"
        )


def select_ticket(desk):
    """从公开活动详情选择票种，实名时再收集必要信息。"""
    event_id = integer("活动编号")
    public_detail(desk, event_id)
    ticket_id = integer("票种编号")
    offer = desk.run(bookings.offer_for, ticket_id)
    if offer["event_id"] != event_id:
        raise RuleError("票种不属于所选活动。")
    name = document = ""
    if offer["named"]:
        name = ask("姓名")
        document = ask("十八位演示证件号")
    return ticket_id, name, document


def register(desk):
    """提交后立即展示凭证或待付款的截止时间。"""
    ticket_id, name, document = select_ticket(desk)
    key = ask("报名请求编号（可留空，重试时可沿用）")
    booking_id = desk.run(bookings.register, ticket_id, name, document, key)
    print_order(desk.run(bookings.owned, booking_id))


def wait_for_ticket(desk):
    """主动排队，提交成功后可在个人候补记录查看顺位。"""
    ticket_id, name, document = select_ticket(desk)
    waiting_id = desk.run(bookings.join_waiting, ticket_id, name, document)
    print(f"已加入候补，编号 {waiting_id}。")


def show_waiting(desk):
    """显示仍在排队的名次以及递补后对应的报名编号。"""
    rows = desk.run(bookings.my_waiting)
    if not rows:
        print("暂无候补记录。")
    for row in rows:
        info = row["state"]
        if info == "排队中":
            info = f"排队中，第 {row['position']} 位"
        elif row["booking_id"]:
            info = f"已递补为报名 {row['booking_id']}"
        print(
            f"候补 {row['id']}  {row['title']} / {row['session_name']}"
            f" / {row['ticket_name']}  {info}"
        )


def leave(desk):
    """按候补编号退出自己的队列。"""
    waiting_id = integer("候补编号")
    desk.run(bookings.leave_waiting, waiting_id)
    print("已退出候补。")


def pay(desk):
    """展示金额，经本人确认后执行模拟付款。"""
    booking_id = integer("报名编号")
    row = desk.run(bookings.owned, booking_id)
    print_order(row)
    if yes(f"模拟支付 {money(row['cents'])} 元"):
        credential = desk.run(bookings.pay, booking_id)
        print(f"付款成功，入场凭证 {credential}。")


def cancel(desk):
    """展示即将退回的票种与金额，确认后提交。"""
    booking_id = integer("报名编号")
    row = desk.run(bookings.owned, booking_id)
    print_order(row)
    if yes("确认退回此报名"):
        state = desk.run(bookings.cancel, booking_id)
        print(f"报名 {booking_id} {state}。")


def inbox(desk):
    """显示登录账号收到的消息，不展示其他账号的信息。"""
    rows = desk.run(reports.messages)
    if not rows:
        print("暂无消息。")
    for row in rows:
        print(f"{show_time(row['created_at'])}  {row['body']}")


def workspace(desk):
    """参与者的完整操作菜单。"""
    print("当前公开活动")
    print_results(desk.run(catalog.search))
    menu(
        desk.actor.label + " · 参与者",
        [
            ("筛选活动", lambda: browse(desk)),
            ("查看活动与票种编号", lambda: public_detail(desk)),
            ("报名", lambda: register(desk)),
            ("模拟付款", lambda: pay(desk)),
            ("我的票夹", lambda: show_wallet(desk)),
            ("报名详情与资金记录", lambda: order_detail(desk)),
            ("退票", lambda: cancel(desk)),
            ("加入候补", lambda: wait_for_ticket(desk)),
            ("我的候补", lambda: show_waiting(desk)),
            ("退出候补", lambda: leave(desk)),
            ("我的消息", lambda: inbox(desk)),
        ],
        back="退出账号",
    )
