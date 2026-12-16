"""组织者和管理员使用的活动、认证和操作记录页面。"""

import tkinter as tk
from tkinter import ttk

from ticketing import catalog, organizations, reports
from ticketing.console import plan_text
from ticketing.core import ORGANIZER, show_time
from ticketing.gui.editor import EventEditor
from ticketing.gui.inventory import GrantsDialog, InventoryDialog
from ticketing.gui.widgets import (
    Dialog,
    Form,
    Page,
    Readout,
    Table,
    bar,
    button,
    enable,
    field_line,
)


class EventsPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.organizer = self.desk.actor.role == ORGANIZER
        actions = bar(self)
        if self.organizer:
            button(actions, "新建活动", lambda: EventEditor(self), primary=True)
            self.edit = button(
                actions,
                "修订草稿",
                lambda: EventEditor(self, self.table.require()),
            )
            self.submit = button(
                actions, "提交审核", lambda: self.transition(True)
            )
            self.withdraw = button(
                actions, "撤回送审", lambda: self.transition(False)
            )
        else:
            self.approve = button(
                actions, "通过版本", lambda: self.review(True), primary=True
            )
            self.reject = button(
                actions, "驳回版本", lambda: self.review(False)
            )
        self.table = Table(
            self,
            [
                ("活动", 180),
                ("举办组织", 140),
                ("版本", 55),
                ("状态", 80),
                ("地点", 125),
            ],
            height=4,
            on_select=self.select,
            empty="暂无可管理的活动",
        )
        self.table.pack(fill="both", expand=True)
        controls = bar(self)
        self.history = button(
            controls,
            "版本历史",
            lambda: HistoryDialog(self, self.table.require()),
        )
        self.inventory = button(
            controls,
            "库存与名单",
            lambda: InventoryDialog(self, self.table.require()),
        )
        if self.organizer:
            self.grants = button(
                controls,
                "检票授权",
                lambda: GrantsDialog(self, self.table.require()),
            )
        ttk.Label(self, text="当前版本配置", style="Heading.TLabel").pack(
            anchor="w", pady=(6, 4)
        )
        self.detail = Readout(self, 8)
        self.detail.pack(fill="both", expand=True)

    def refresh(self, focus=None):
        current = self.table.current()
        if focus is None and current:
            focus = current["event_id"]
        rows = self.run(catalog.managed)
        index = next(
            (i for i, r in enumerate(rows) if r["event_id"] == focus), 0
        )
        self.table.fill(
            rows,
            lambda r: (
                r["title"],
                r["organization"],
                f"v{r['number']}",
                "已取消" if r["cancelled"] else r["state"],
                r["place"],
            ),
            index=index,
        )
        self.select()

    def select(self):
        row = self.table.current()
        state = row["state"] if row and not row["cancelled"] else ""
        plan = (
            self.run(catalog.review_details, row["event_id"], row["id"])
            if row
            else None
        )
        if self.organizer:
            editable = state in ("草稿", "已驳回") or (
                state == "已发布"
                and plan.sessions
                and self.desk.now < min(s.opens for s in plan.sessions)
            )
            enable(self.edit, editable)
            enable(self.submit, state == "草稿")
            enable(self.withdraw, state == "待审核")
            enable(self.grants, bool(state))
        else:
            enable(self.approve, state == "待审核")
            enable(self.reject, state == "待审核")
        enable(self.history, row is not None)
        enable(self.inventory, row is not None)
        if not row:
            self.detail.write("")
            return
        summary = plan_text(plan)
        if row["reason"]:
            summary += f"\n审核意见：{row['reason']}"
        if row["cancelled"]:
            summary += f"\n取消原因：{row['cancelled']}"
        self.detail.write(summary)

    def transition(self, submit):
        row = self.table.require()
        self.run(
            catalog.submit if submit else catalog.withdraw, row["event_id"]
        )
        self.refresh()
        self.app.notice(
            "当前版本已送审。" if submit else "已撤回，可继续修改草稿。"
        )

    def review(self, approve):
        row = self.table.require()
        title = "通过版本" if approve else "驳回版本"

        def decide(values):
            state = self.run(
                catalog.review,
                row["event_id"],
                row["id"],
                approve,
                values["审核意见"],
            )
            self.refresh()
            self.app.notice(f"{row['title']} v{row['number']} {state}。")

        return Form(
            self,
            title,
            [("审核意见", "")],
            decide,
            hint=f"{row['title']} · v{row['number']}。通过后活动公开，驳回需说明原因。",
            accept=title,
        )


class HistoryDialog(Dialog):
    def __init__(self, page, record):
        super().__init__(page, f"版本历史 · {record['title']}")
        self.page, self.key = page, record["event_id"]
        self.table = Table(
            self.body,
            [("版本", 60), ("状态", 85), ("审核意见", 310)],
            height=3,
            on_select=self.select,
        )
        self.table.pack(fill="x")
        self.detail = Readout(self.body, 11)
        self.detail.pack(fill="both", expand=True, pady=8)
        button(bar(self.body), "关闭", self.close)
        rows = page.run(catalog.history, self.key)
        self.table.fill(
            rows,
            lambda r: (f"v{r['number']}", r["state"], r["reason"]),
            index=len(rows) - 1,
        )
        self.select()

    def select(self):
        row = self.table.current()
        if row:
            self.detail.write(
                plan_text(
                    self.page.run(catalog.review_details, self.key, row["id"])
                )
            )


class CertificationPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.organizer = self.desk.actor.role == ORGANIZER
        self.table = Table(
            self,
            [("申请号", 65), ("组织", 150), ("状态", 90), ("审核时间", 170)],
            on_select=self.select,
            empty="尚未提交认证申请",
        )
        self.table.pack(fill="both", expand=True)
        self.detail = Readout(self, 4)
        self.detail.pack(fill="x", pady=(10, 0))
        actions = bar(self)
        if self.organizer:
            self.apply = button(
                actions, "提交 / 补交材料", self.materials, primary=True
            )
        else:
            self.approve = button(
                actions, "通过认证", lambda: self.review(True), primary=True
            )
            self.reject = button(
                actions, "驳回认证", lambda: self.review(False)
            )

    def refresh(self):
        self.table.fill(
            self.run(organizations.applications),
            lambda r: (
                r["id"],
                r["organization"],
                r["state"],
                show_time(r["decided_at"]),
            ),
        )
        self.select()

    def select(self):
        row = self.table.current()
        state = row["state"] if row else ""
        self.detail.write(
            f"组织证明材料  {row['materials']}\n审核意见  {row['reason'] or '—'}"
            if row
            else ""
        )
        if self.organizer:
            latest = (
                self.table.records[0]["state"] if self.table.records else ""
            )
            enable(self.apply, latest not in ("待审核", "已通过"))
        else:
            enable(self.approve, state == "待审核")
            enable(self.reject, state == "待审核")

    def materials(self):
        row = self.table.records[0] if self.table.records else None

        def submit(values):
            key = self.run(organizations.apply, values["证明材料"])
            self.refresh()
            self.app.notice(f"认证申请 {key} 已送审。")

        return Form(
            self,
            "提交组织证明",
            [
                (
                    "证明材料",
                    row["materials"]
                    if row and row["state"] == "已驳回"
                    else "",
                )
            ],
            submit,
            accept="提交认证",
        )

    def review(self, approve):
        row = self.table.require()
        title = "通过认证" if approve else "驳回认证"

        def submit(values):
            state = self.run(
                organizations.review, row["id"], approve, values["审核意见"]
            )
            self.refresh()
            self.app.notice(f"{row['organization']} {state}。")

        return Form(
            self,
            title,
            [("审核意见", "")],
            submit,
            hint=row["organization"],
            accept=title,
        )


class AuditPage(Page):
    def __init__(self, app):
        super().__init__(app)
        controls = bar(self)
        self.event, self.user, self.action = (
            tk.StringVar(self) for _ in range(3)
        )
        self.options = {"全部活动": None}
        self.options.update(
            {
                f"{r['event_id']} · {r['title']}": r["event_id"]
                for r in self.run(catalog.managed)
            }
        )
        self.event.set("全部活动")
        ttk.Combobox(
            controls,
            textvariable=self.event,
            values=list(self.options),
            state="readonly",
            width=18,
        ).pack(side="left", padx=(0, 9))
        field_line(controls, "账号", self.user, 11)
        field_line(controls, "动作", self.action, 11)
        button(controls, "查询", self.refresh, primary=True)
        self.table = Table(
            self,
            [
                ("时间", 150),
                ("账号", 90),
                ("活动号", 60),
                ("动作", 85),
                ("内容", 240),
            ],
            on_select=self.select,
            empty="没有匹配的操作记录",
        )
        self.table.pack(fill="both", expand=True)
        self.detail = Readout(self, 3)
        self.detail.pack(fill="x", pady=(8, 0))

    def select(self):
        row = self.table.current()
        self.detail.write(row["detail"] if row else "")

    def refresh(self):
        rows = self.run(
            reports.audit,
            self.options[self.event.get()],
            self.user.get().strip(),
            self.action.get().strip(),
        )
        self.table.fill(
            rows,
            lambda r: (
                show_time(r["created_at"]),
                r["username"],
                r["event_id"] or "—",
                r["action"],
                r["detail"],
            ),
        )
        self.select()
