"""活动草稿编辑器。一个草稿包含多个场次，每场可配置多个票种。"""

import tkinter as tk
from tkinter import messagebox, ttk

from ticketing import catalog, inputs, organizations
from ticketing.core import RuleError, money, show_time
from ticketing.gui.widgets import Dialog, Form, Table, bar, button, enable


class EventEditor(Dialog):
    def __init__(self, page, record=None):
        self.page = page
        self.event_id = record["event_id"] if record else None
        self.version_id = None
        if record:
            version, self.plan = page.run(catalog.editable_plan, self.event_id)
            self.version_id = version["id"]
        else:
            if not page.run(organizations.is_certified, page.desk.actor.id):
                raise RuleError("请先在“组织认证”中完成认证。")
            self.plan = catalog.EventPlan("", "", "", "")
        super().__init__(page, "编辑活动草稿" if record else "新建活动草稿")
        fields = ttk.Frame(self.body)
        fields.pack(fill="x")
        fields.columnconfigure(1, weight=1)
        self.fields = {}
        for i, (label, key) in enumerate(
            (
                ("活动名称", "title"),
                ("举办地点", "place"),
                ("活动简介", "description"),
                ("举办证明", "proof"),
            )
        ):
            ttk.Label(fields, text=label).grid(
                row=i, column=0, sticky="w", padx=(0, 12), pady=2
            )
            var = tk.StringVar(self, value=getattr(self.plan, key))
            self.fields[key] = var
            entry = ttk.Entry(fields, textvariable=var, width=60)
            entry.grid(row=i, column=1, sticky="ew", pady=2)
            if i == 0:
                entry.focus_set()
        self.named = tk.BooleanVar(self, value=self.plan.named)
        ttk.Checkbutton(self.body, text="实名报名", variable=self.named).pack(
            anchor="w", pady=2
        )
        session_bar = bar(self.body)
        ttk.Label(session_bar, text="场次", style="Heading.TLabel").pack(
            side="left", padx=(0, 12)
        )
        button(session_bar, "添加场次", lambda: self.session_form(True))
        self.edit_session = button(
            session_bar, "修改", lambda: self.session_form(False)
        )
        self.drop_session = button(
            session_bar, "移除", lambda: self.remove(True)
        )
        self.sessions = Table(
            self.body,
            [("场次", 120), ("举办时间", 160), ("容量", 55), ("每人限额", 65)],
            height=2,
            on_select=self.select_session,
        )
        self.sessions.pack(fill="x")
        ticket_bar = bar(self.body)
        ttk.Label(ticket_bar, text="本场票种", style="Heading.TLabel").pack(
            side="left", padx=(0, 12)
        )
        self.add_ticket = button(
            ticket_bar, "添加票种", lambda: self.ticket_form(True)
        )
        self.edit_ticket = button(
            ticket_bar, "修改", lambda: self.ticket_form(False)
        )
        self.drop_ticket = button(
            ticket_bar, "移除", lambda: self.remove(False)
        )
        self.tickets = Table(
            self.body,
            [("票种", 170), ("票价（元）", 90), ("配额", 85)],
            height=2,
            on_select=self.select_ticket,
        )
        self.tickets.pack(fill="x")
        self.error = tk.StringVar(self)
        ttk.Label(
            self.body, textvariable=self.error, style="Error.TLabel"
        ).pack(anchor="w")
        actions = bar(self.body)
        button(actions, "保存草稿", self.save, primary=True)
        button(actions, "取消", self.close)
        self.refresh_sessions()

    def refresh_sessions(self, index=0):
        self.sessions.fill(
            self.plan.sessions,
            lambda s: (s.name, show_time(s.starts), s.capacity, s.person_limit),
            index=index,
        )
        self.select_session()

    def select_session(self):
        session = self.sessions.current()
        for widget in (self.edit_session, self.drop_session, self.add_ticket):
            enable(widget, session is not None)
        self.refresh_tickets()

    def refresh_tickets(self, index=0):
        session = self.sessions.current()
        self.tickets.fill(
            session.tickets if session else [],
            lambda t: (t.name, money(t.cents), t.capacity),
            index=index,
        )
        self.select_ticket()

    def select_ticket(self):
        for widget in (self.edit_ticket, self.drop_ticket):
            enable(widget, self.tickets.current() is not None)

    def session_form(self, new):
        if new:
            now = int(self.page.desk.clock())
            start = now + 21 * catalog.DAY
            item = catalog.SessionPlan(
                "", now + catalog.DAY, start - 3600, start, start + 7200, 10
            )
        else:
            item = self.sessions.require()
        fields = [
            ("场次名称", item.name),
            ("开售时间", show_time(item.opens)),
            ("报名截止", show_time(item.closes)),
            ("举办开始", show_time(item.starts)),
            ("举办结束", show_time(item.ends)),
            ("场次容量", item.capacity),
            ("每人限额", item.person_limit),
        ]

        def apply(values):
            session = catalog.SessionPlan(
                values["场次名称"],
                inputs.timestamp(values["开售时间"]),
                inputs.timestamp(values["报名截止"]),
                inputs.timestamp(values["举办开始"]),
                inputs.timestamp(values["举办结束"]),
                inputs.number(values["场次容量"]),
                inputs.number(values["每人限额"]),
                item.tickets,
            )
            if new:
                index = len(self.plan.sessions)
                self.plan.sessions.append(session)
            else:
                index = self.sessions.index()
                self.plan.sessions[index] = session
            self.refresh_sessions(index)

        return Form(
            self,
            "添加场次" if new else "修改场次",
            fields,
            apply,
            hint="请使用本机时间，格式为 YYYY-MM-DD HH:MM。",
        )

    def ticket_form(self, new):
        session = self.sessions.require()
        item = catalog.TicketPlan("", 0, 1) if new else self.tickets.require()
        fields = [
            ("票种名称", item.name),
            ("票价（元）", money(item.cents)),
            ("票种配额", item.capacity),
        ]

        def apply(values):
            ticket = catalog.TicketPlan(
                values["票种名称"],
                inputs.cents(values["票价（元）"]),
                inputs.number(values["票种配额"]),
            )
            if new:
                index = len(session.tickets)
                session.tickets.append(ticket)
            else:
                index = self.tickets.index()
                session.tickets[index] = ticket
            self.refresh_tickets(index)

        return Form(self, "添加票种" if new else "修改票种", fields, apply)

    def remove(self, session):
        table = self.sessions if session else self.tickets
        item = table.require()
        if not messagebox.askyesno(
            "移除配置", f"从本草稿移除「{item.name}」？", parent=self
        ):
            return
        index = table.index()
        if session:
            self.plan.sessions.pop(index)
            self.refresh_sessions(index)
        else:
            self.sessions.require().tickets.pop(index)
            self.refresh_tickets(index)

    def save(self):
        for key, var in self.fields.items():
            setattr(self.plan, key, var.get().strip())
        self.plan.named = self.named.get()
        try:
            key = self.page.run(
                catalog.save, self.plan, self.event_id, self.version_id
            )
        except RuleError as exc:
            self.error.set(str(exc))
            return
        self.page.refresh(focus=key)
        self.page.app.notice(f"活动 {key} 的草稿已保存。")
        self.close()
