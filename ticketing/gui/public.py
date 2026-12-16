"""公开目录、个人票夹、候补、消息和现场验票。"""

import tkinter as tk
from tkinter import messagebox, ttk

from ticketing import bookings, catalog, inputs, operations, reports
from ticketing.core import PARTICIPANT, money, show_time
from ticketing.gui.widgets import (
    Form,
    Page,
    Readout,
    Table,
    bar,
    button,
    enable,
    field_line,
)


class CatalogPage(Page):
    """上表选择活动，下表选择票种，报名直接使用所选票种。"""

    def __init__(self, app):
        super().__init__(app)
        self.page_number = 1
        self.keyword, self.place, self.start, self.end = (
            tk.StringVar(self) for _ in range(4)
        )
        self.available = tk.BooleanVar(self)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=2, minsize=58)
        self.rowconfigure(5, weight=1, minsize=58)
        filters = ttk.Frame(self)
        filters.grid(row=0, column=0, sticky="ew")
        search = bar(filters)
        field_line(search, "关键词", self.keyword, 18).bind(
            "<Return>", lambda _: self.search()
        )
        field_line(search, "地点", self.place, 14).bind(
            "<Return>", lambda _: self.search()
        )
        ttk.Checkbutton(
            search,
            text="仅看可报名",
            variable=self.available,
            command=self.search,
        ).pack(side="left")
        dates = bar(filters)
        field_line(dates, "举办日期", self.start, 12)
        field_line(dates, "至", self.end, 12)
        ttk.Label(dates, text="YYYY-MM-DD", style="Muted.TLabel").pack(
            side="left", padx=(0, 12)
        )
        button(dates, "查询", self.search, primary=True)
        button(dates, "清空", self.clear)
        self.events = Table(
            self,
            [("活动名称", 260), ("地点", 180), ("最早匹配场次", 170)],
            height=3,
            on_select=self.select_event,
            empty="没有符合条件的活动",
        )
        self.events.grid(row=1, column=0, sticky="nsew")
        pager = ttk.Frame(self)
        pager.grid(row=2, column=0, sticky="ew", pady=5)
        self.previous = button(pager, "上一页", lambda: self.turn(-1))
        self.next = button(pager, "下一页", lambda: self.turn(1))
        self.counter = ttk.Label(pager, style="Muted.TLabel")
        self.counter.pack(side="left", padx=5)
        self.heading = ttk.Label(self, style="Heading.TLabel")
        self.heading.grid(row=3, column=0, sticky="w", pady=(6, 2))
        self.description = ttk.Label(self, style="Muted.TLabel", wraplength=820)
        self.description.grid(row=4, column=0, sticky="ew", pady=(0, 7))
        self.offers = Table(
            self,
            [
                ("场次", 150),
                ("票种", 150),
                ("票价（元）", 82),
                ("余票 / 配额", 90),
                ("报名状态", 85),
            ],
            height=3,
            on_select=self.select_offer,
            empty="请选择有票种的活动",
        )
        self.offers.grid(row=5, column=0, sticky="nsew")
        self.times = ttk.Label(self, style="Muted.TLabel")
        self.times.grid(row=6, column=0, sticky="w", pady=6)
        actions = ttk.Frame(self)
        actions.grid(row=7, column=0, sticky="ew", pady=4)
        actor = self.desk.actor
        self.book = self.queue = None
        if not actor:
            button(actions, "登录后报名", app.account, primary=True)
        elif actor.role == PARTICIPANT:
            self.book = button(
                actions, "报名", lambda: self.enroll(False), primary=True
            )
            self.queue = button(actions, "加入候补", lambda: self.enroll(True))

    def clear(self):
        for var in (self.keyword, self.place, self.start, self.end):
            var.set("")
        self.available.set(False)
        self.search()

    def search(self):
        self.page_number = 1
        self.refresh()

    def turn(self, offset):
        self.page_number += offset
        self.refresh()

    def refresh(self):
        rows = self.run(
            catalog.search,
            self.keyword.get().strip(),
            self.place.get().strip(),
            inputs.day_bound(self.start.get().strip()),
            inputs.day_bound(self.end.get().strip(), include_day=True),
            self.available.get(),
            self.page_number,
        )
        self.events.fill(
            rows,
            lambda r: (r["title"], r["place"], show_time(r["first_start"])),
            keep="event_id",
        )
        self.counter.configure(
            text=f"第 {self.page_number} 页 · 本页 {len(rows)} 项活动"
        )
        enable(self.previous, self.page_number > 1)
        enable(self.next, len(rows) == catalog.PAGE_SIZE)
        self.select_event()
        self.app.notice("选择活动可查看各场次的报名时间和票种。")

    def select_event(self):
        row = self.events.current()
        offers = []
        if row:
            version, offers = self.run(catalog.details, row["event_id"])
            self.heading.configure(text=version["title"])
            named = "实名报名" if version["named"] else "非实名报名"
            self.description.configure(
                text=f"{version['place']}  ·  {named}    |    {version['description']}"
            )
        else:
            self.heading.configure(text="活动详情")
            self.description.configure(text="")
        self.offers.fill(
            offers,
            lambda r: (
                r["session_name"],
                r["name"],
                money(r["cents"]),
                f"{r['remaining']} / {r['capacity']}",
                catalog.sale_status(r, self.desk.now),
            ),
            keep="id",
        )
        self.select_offer()

    def select_offer(self):
        row = self.offers.current()
        sale = catalog.sale_status(row, self.desk.now) if row else ""
        if self.book is not None:
            enable(self.book, sale == "可报名")
            enable(self.queue, sale == "可候补")
        self.times.configure(
            text=(
                f"报名  {show_time(row['opens'])} 至 {show_time(row['closes'])}\n"
                f"举办  {show_time(row['starts'])} 至 {show_time(row['ends'])}    每人限 {row['person_limit']} 张"
            )
            if row
            else ""
        )

    def enroll(self, waiting):
        row = self.offers.require()
        fields = [("姓名", ""), ("证件号码", "")] if row["named"] else []
        name = "加入候补" if waiting else "确认报名"
        if not waiting:
            fields.append(("请求编号（可留空）", ""))

        def submit(values):
            identity = (values.get("姓名", ""), values.get("证件号码", ""))
            if waiting:
                key = self.run(bookings.join_waiting, row["id"], *identity)
                self.app.open("候补记录")
                self.app.notice(f"已加入候补，记录编号 {key}。")
            else:
                key = self.run(
                    bookings.register,
                    row["id"],
                    *identity,
                    values["请求编号（可留空）"] or None,
                )
                self.app.open("我的票夹")
                self.app.notice(f"报名 {key} 已保存，可在票夹查看状态。")

        return Form(
            self,
            name,
            fields,
            submit,
            hint=f"{row['title']} · {row['session_name']} · {row['name']}（{money(row['cents'])} 元）",
            accept=name,
        )


class WalletPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.orders = Table(
            self,
            [
                ("报名号", 55),
                ("活动", 170),
                ("场次", 115),
                ("票种", 100),
                ("金额（元）", 75),
                ("状态", 72),
            ],
            on_select=self.select,
            empty="还没有报名，可前往“发现活动”选择票种",
        )
        self.orders.pack(fill="both", expand=True)
        ttk.Label(self, text="票据与资金记录", style="Heading.TLabel").pack(
            anchor="w", pady=(12, 4)
        )
        self.detail = Readout(self, 7)
        self.detail.pack(fill="x")
        actions = bar(self)
        self.pay = button(
            actions, "模拟付款", lambda: self.change(True), primary=True
        )
        self.cancel = button(
            actions, "取消报名 / 退票", lambda: self.change(False)
        )
        self.copy = button(actions, "复制入场凭证", self.copy_code)

    def refresh(self):
        self.orders.fill(
            self.run(bookings.wallet),
            lambda r: (
                r["id"],
                r["title"],
                r["session_name"],
                r["ticket_name"],
                money(r["cents"]),
                r["state"],
            ),
            keep="id",
        )
        self.select()

    def select(self):
        row = self.orders.current()
        order = self.run(bookings.owned, row["id"]) if row else None
        state = order["state"] if order else ""
        enable(self.pay, state == "待支付")
        enable(
            self.cancel,
            state in ("待支付", "已报名") and self.desk.now < order["closes"],
        )
        enable(self.copy, state == "已报名")
        if not order:
            self.detail.write("")
            return
        lines = [
            f"报名 {order['id']}    {order['title']} · {order['session_name']} · {order['ticket_name']}",
            f"状态  {state}    报名时间  {show_time(order['created_at'])}",
        ]
        if state == "待支付":
            lines.append(
                f"须在 {show_time(order['deadline'])} 前支付 {money(order['cents'])} 元"
            )
        if state == "已报名":
            lines.append(f"入场凭证  {order['credential']}")
        if order["checked_at"] is not None:
            lines.append(f"核销时间  {show_time(order['checked_at'])}")
        if order["last_four"]:
            lines.append(
                f"实名信息  {order['name']} · 证件尾号 {order['last_four']}"
            )
        payments = self.run(bookings.transactions, order["id"])
        lines.extend(
            f"{show_time(tx['created_at'])}    {tx['kind']}  {money(tx['cents'])} 元"
            for tx in payments
        )
        if not payments:
            lines.append("暂无资金记录")
        self.detail.write("\n".join(lines))

    def change(self, paying):
        row = self.orders.require()
        title = "模拟付款" if paying else "取消报名 / 退票"
        prompt = (
            f"为报名 {row['id']} 支付 {money(row['cents'])} 元？"
            if paying
            else f"确认退回报名 {row['id']}？"
        )
        if not messagebox.askyesno(title, prompt, parent=self):
            return
        if paying:
            self.run(bookings.pay, row["id"])
            result = "已付款，入场凭证已签发。"
        else:
            result = self.run(bookings.cancel, row["id"])
        self.refresh()
        self.app.notice(result)

    def copy_code(self):
        row = self.orders.require()
        self.clipboard_clear()
        self.clipboard_append(row["credential"])
        self.app.notice("入场凭证已复制。")


class WaitingPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.table = Table(
            self,
            [
                ("候补号", 60),
                ("活动", 150),
                ("场次", 120),
                ("票种", 90),
                ("状态", 65),
                ("队列位置", 68),
                ("递补报名号", 76),
            ],
            on_select=self.select,
            empty="还没有候补记录",
        )
        self.table.pack(fill="both", expand=True)
        actions = bar(self)
        self.leave_button = button(actions, "退出候补", self.leave)
        button(actions, "查看我的票夹", lambda: app.open("我的票夹"))

    def refresh(self):
        self.table.fill(
            self.run(bookings.my_waiting),
            lambda r: (
                r["id"],
                r["title"],
                r["session_name"],
                r["ticket_name"],
                r["state"],
                r["position"] if r["state"] == "排队中" else "—",
                r["booking_id"] or "—",
            ),
            keep="id",
        )
        self.select()

    def select(self):
        row = self.table.current()
        enable(self.leave_button, row is not None and row["state"] == "排队中")

    def leave(self):
        row = self.table.require()
        if messagebox.askyesno(
            "退出候补", f"退出「{row['ticket_name']}」的候补？", parent=self
        ):
            self.run(bookings.leave_waiting, row["id"])
            self.refresh()
            self.app.notice("已退出候补。")


class MessagesPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.table = Table(
            self,
            [("时间", 160), ("消息", 500)],
            on_select=self.select,
            empty="暂无消息",
        )
        self.table.pack(fill="both", expand=True)
        self.detail = Readout(self, 3)
        self.detail.pack(fill="x", pady=(10, 0))

    def select(self):
        row = self.table.current()
        self.detail.write(row["body"] if row else "")

    def refresh(self):
        self.table.fill(
            self.run(reports.messages),
            lambda r: (show_time(r["created_at"]), r["body"]),
        )
        self.select()


class InspectorPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.table = Table(
            self,
            [
                ("授权活动", 180),
                ("场次", 130),
                ("验票开始", 160),
                ("验票结束", 160),
            ],
            empty="当前没有已授权且尚未结束的场次",
        )
        self.table.pack(fill="both", expand=True)
        self.code = tk.StringVar(self)
        controls = bar(self)
        entry = field_line(controls, "入场凭证", self.code, 28)
        entry.bind("<Return>", lambda _: self.inspect())
        self.verify = button(
            controls, "核销所选场次", self.inspect, primary=True
        )

    def refresh(self):
        self.table.fill(
            self.run(operations.assignments),
            lambda r: (
                r["title"],
                r["session_name"],
                show_time(r["starts"]),
                show_time(r["ends"]),
            ),
        )
        enable(self.verify, bool(self.table.records))

    def inspect(self):
        row = self.table.require()
        ticket = self.run(
            operations.check_in, row["session_id"], self.code.get()
        )
        self.code.set("")
        self.app.notice(f"核销成功 · {row['session_name']} · {ticket}")
