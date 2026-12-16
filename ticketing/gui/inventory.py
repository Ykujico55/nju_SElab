"""活动管理中的逐场库存、名单导出、取消与检票授权。"""

from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ticketing import operations, reports
from ticketing.core import RuleError
from ticketing.gui.widgets import Dialog, Form, Table, bar, button, enable


class InventoryDialog(Dialog):
    def __init__(self, page, record):
        super().__init__(page, f"库存与名单 · {record['title']}")
        self.page, self.record = page, record
        ttk.Label(self.body, text=record["title"], style="Heading.TLabel").pack(
            anchor="w"
        )
        self.sessions = Table(
            self.body,
            [("场次", 160), ("总容量", 80), ("未分配", 80)],
            height=3,
            on_select=self.select_session,
        )
        self.sessions.pack(fill="x", pady=6)
        self.offers = Table(
            self.body,
            [
                ("本场票种", 130),
                ("配额", 55),
                ("剩余", 55),
                ("预占", 55),
                ("已报名占用", 82),
                ("冻结", 55),
                ("签到", 55),
                ("缺席", 55),
                ("状态", 75),
            ],
            height=4,
        )
        self.offers.pack(fill="both", expand=True)
        actions = bar(self.body)
        button(
            actions,
            "导出名单 CSV",
            lambda: self.scope_form(False),
            primary=True,
        )
        self.cancel = button(
            actions, "按范围取消", lambda: self.scope_form(True)
        )
        enable(
            self.cancel, record["state"] == "已发布" and not record["cancelled"]
        )
        button(actions, "关闭", self.close)
        self.feedback = ttk.Label(
            self.body, wraplength=640, style="Muted.TLabel"
        )
        self.feedback.pack(anchor="w")
        self.refresh()

    def refresh(self):
        index = self.sessions.index() or 0
        self.sessions.fill(
            self.page.run(reports.capacity, self.record["event_id"]),
            lambda pair: (
                pair[0]["name"],
                pair[0]["capacity"],
                pair[0]["unallocated"],
            ),
            index=index,
        )
        self.select_session()

    def select_session(self):
        pair = self.sessions.current()
        self.offers.fill(
            pair[1] if pair else [],
            lambda r: (
                r["name"],
                r["capacity"],
                r["remaining"],
                r["held"],
                r["occupied"],
                r["frozen"],
                r["checked"],
                r["absent"],
                "已取消"
                if r["event_cancelled"]
                or r["session_cancelled"]
                or r["cancelled"]
                else "有效",
            ),
        )

    def scope_form(self, cancel):
        key = self.record["event_id"]
        scopes = {f"整场活动 · {self.record['title']}": ("活动", key)}
        pair = self.sessions.current()
        offer = self.offers.current()
        if pair:
            session = pair[0]
            scopes[f"所选场次 · {session['name']}"] = ("场次", session["id"])
        if offer:
            scopes[f"所选票种 · {offer['session_name']} / {offer['name']}"] = (
                "票种",
                offer["id"],
            )
        states = (
            "全部",
            "待支付",
            "已报名",
            "已取消",
            "已退款",
            "已签到",
            "已过期",
        )
        choices = {"范围": list(scopes), "报名状态": states}
        fields = [("范围", list(scopes)[-1] if cancel else next(iter(scopes)))]
        fields.append(("取消原因", "") if cancel else ("报名状态", "全部"))

        def submit(values):
            scope, object_id = scopes[values["范围"]]
            if cancel:
                if not values["取消原因"]:
                    raise RuleError("请填写取消原因。")
                if not messagebox.askyesno(
                    "确认管理取消",
                    f"取消「{values['范围']}」并处理相关报名？",
                    parent=self.grab_current(),
                ):
                    return
                count = self.page.run(
                    operations.cancel_scope,
                    key,
                    scope,
                    object_id,
                    values["取消原因"],
                )
                self.page.refresh(focus=key)
                self.page.app.notice(f"已取消{scope}，处理 {count} 笔报名。")
                if scope == "活动":
                    enable(self.cancel, False)
                self.refresh()
                self.feedback.configure(
                    text=f"已取消{scope}，处理 {count} 笔报名。"
                )
            else:
                path = filedialog.asksaveasfilename(
                    parent=self.grab_current(),
                    title="导出脱敏名单",
                    defaultextension=".csv",
                    filetypes=[("CSV 文件", "*.csv")],
                    initialfile=f"活动{key}名单.csv",
                )
                if not path:
                    return
                state = values["报名状态"]
                content = self.page.run(
                    reports.roster,
                    key,
                    object_id if scope == "场次" else None,
                    object_id if scope == "票种" else None,
                    "" if state == "全部" else state,
                )
                try:
                    with Path(path).open(
                        "w", encoding="utf-8-sig", newline=""
                    ) as output:
                        output.write(content)
                except OSError as exc:
                    raise RuleError(f"无法写入文件：{exc}") from exc
                self.feedback.configure(text=f"名单已导出到 {path}")

        return Form(
            self,
            "取消指定范围" if cancel else "导出报名名单",
            fields,
            submit,
            choices=choices,
            accept="继续取消" if cancel else "选择保存位置",
        )


class GrantsDialog(Dialog):
    def __init__(self, page, record):
        super().__init__(page, f"检票授权 · {record['title']}")
        self.page, self.key = page, record["event_id"]
        self.table = Table(
            self.body,
            [("账号", 105), ("检票人员", 130), ("状态", 90)],
            height=3,
            on_select=self.select,
        )
        self.table.pack(fill="both", expand=True)
        actions = bar(self.body)
        self.grant = button(
            actions, "授予权限", lambda: self.change(True), primary=True
        )
        self.revoke = button(actions, "撤销权限", lambda: self.change(False))
        button(actions, "关闭", self.close)
        self.refresh()

    def refresh(self):
        self.table.fill(
            self.page.run(operations.inspectors, self.key),
            lambda r: (
                r["username"],
                r["label"],
                "已授权" if r["granted"] else "未授权",
            ),
        )
        self.select()

    def select(self):
        row = self.table.current()
        enable(self.grant, row is not None and not row["granted"])
        enable(self.revoke, row is not None and row["granted"])

    def change(self, enabled):
        self.page.run(
            operations.grant,
            self.key,
            self.table.require()["username"],
            enabled,
        )
        self.refresh()
