"""聚场桌面窗口及按账号身份显示的导航。"""

import tkinter as tk
from tkinter import messagebox, ttk

from ticketing.core import (
    ACCOUNTS,
    ADMIN,
    DEMO_PASSWORD,
    INSPECTOR,
    ORGANIZER,
    PARTICIPANT,
    RuleError,
)
from ticketing.gui.management import AuditPage, CertificationPage, EventsPage
from ticketing.gui.public import (
    CatalogPage,
    InspectorPage,
    MessagesPage,
    WaitingPage,
    WalletPage,
)
from ticketing.gui.widgets import (
    BLUE,
    FONT,
    INK,
    NAVY,
    PAPER,
    SOFT,
    Form,
    styling,
)

PAGES = {
    "发现活动": CatalogPage,
    "我的票夹": WalletPage,
    "候补记录": WaitingPage,
    "消息": MessagesPage,
    "活动管理": EventsPage,
    "组织认证": CertificationPage,
    "操作日志": AuditPage,
    "场次验票": InspectorPage,
}
MANAGEMENT = ("活动管理", "组织认证", "操作日志", "消息", "发现活动")
NAVIGATION = {
    None: ("发现活动",),
    PARTICIPANT: ("发现活动", "我的票夹", "候补记录", "消息"),
    ORGANIZER: MANAGEMENT,
    ADMIN: MANAGEMENT,
    INSPECTOR: ("场次验票", "发现活动"),
}


class TicketWindow:
    """导航切换只替换当前页面，数据库连接与登录身份由 Desk 持有。"""

    def __init__(self, root, desk):
        self.root, self.desk = root, desk
        root.title("聚场 · 活动票务与报名")
        width = min(1160, root.winfo_screenwidth() - 40)
        height = min(765, root.winfo_screenheight() - 80)
        root.geometry(f"{width}x{height}")
        root.minsize(min(width, 880), min(height, 600))
        styling(root)
        sidebar = tk.Frame(root, width=176, bg=NAVY)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar,
            text="聚场",
            bg=NAVY,
            fg=PAPER,
            anchor="w",
            font=(FONT, 23, "bold"),
        ).pack(fill="x", padx=20, pady=(22, 0))
        tk.Label(
            sidebar, text="活动票务与报名", anchor="w", bg=NAVY, fg="#b3c5df"
        ).pack(fill="x", padx=22, pady=(2, 25))
        self.nav = tk.Frame(sidebar, bg=NAVY)
        self.nav.pack(fill="x")
        self.identity = tk.StringVar(root)
        self.account_button = tk.Button(
            sidebar,
            relief="flat",
            bg="#2b4264",
            fg=PAPER,
            activebackground=BLUE,
            activeforeground=PAPER,
            bd=0,
            pady=7,
            command=self.account,
        )
        self.account_button.pack(side="bottom", fill="x", padx=14, pady=(5, 18))
        tk.Label(
            sidebar,
            textvariable=self.identity,
            anchor="w",
            bg=NAVY,
            fg=PAPER,
            justify="left",
        ).pack(side="bottom", fill="x", padx=20)
        main = ttk.Frame(root, padding=(20, 16, 20, 10))
        main.pack(side="left", expand=True, fill="both")
        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 8))
        self.title = tk.StringVar(root)
        tk.Label(
            header,
            textvariable=self.title,
            bg=PAPER,
            fg=INK,
            font=(FONT, 21, "bold"),
        ).pack(side="left")
        ttk.Button(
            header, text="刷新", command=lambda: self.page.refresh()
        ).pack(side="right")
        self.status = tk.StringVar(root)
        tk.Label(
            main,
            textvariable=self.status,
            anchor="w",
            bg=SOFT,
            fg=INK,
            padx=9,
            pady=5,
        ).pack(side="bottom", fill="x", pady=(8, 0))
        self.content = ttk.Frame(main)
        self.content.pack(fill="both", expand=True)
        self.page = None
        root.report_callback_exception = self.callback_error
        self.rebuild_navigation()

    def notice(self, text):
        self.status.set(text)

    def callback_error(self, exc_type, error, traceback):
        if not isinstance(error, RuleError):
            tk.Tk.report_callback_exception(
                self.root, exc_type, error, traceback
            )
            return
        self.notice(str(error))
        messagebox.showwarning(
            "操作提示", str(error), parent=self.root.grab_current() or self.root
        )

    def rebuild_navigation(self):
        actor = self.desk.actor
        self.identity.set(f"{actor.label}\n{actor.role}" if actor else "访客")
        self.account_button.configure(
            text="退出登录" if actor else "登录演示账号"
        )
        for widget in self.nav.winfo_children():
            widget.destroy()
        pages = NAVIGATION[actor.role if actor else None]
        self.links = {}
        for name in pages:
            link = tk.Button(
                self.nav,
                text=name,
                anchor="w",
                bd=0,
                padx=18,
                pady=8,
                relief="flat",
                fg=PAPER,
                bg=NAVY,
                activebackground=BLUE,
                activeforeground=PAPER,
                command=lambda title=name: self.open(title),
            )
            link.pack(fill="x", padx=10, pady=2)
            self.links[name] = link
        self.open(pages[0])

    def open(self, name):
        if self.page is not None:
            self.page.destroy()
        self.title.set(name)
        self.notice("")
        for title, link in self.links.items():
            link.configure(background=BLUE if title == name else NAVY)
        self.page = PAGES[name](self)
        self.page.pack(fill="both", expand=True)
        self.page.refresh()

    def account(self):
        if self.desk.actor:
            self.desk.logout()
            self.rebuild_navigation()
            return
        accounts = {
            f"{name} · {label}（{role}）": name
            for name, label, role in ACCOUNTS
        }

        def login(values):
            self.desk.login(accounts[values["账号"]], values["口令"])
            self.rebuild_navigation()

        return Form(
            self.root,
            "登录演示账号",
            [("账号", next(iter(accounts))), ("口令", "")],
            login,
            choices={"账号": list(accounts)},
            secret="口令",
            hint=f"本地演示账号共用口令 {DEMO_PASSWORD}",
            accept="登录",
        )


def run(desk):
    """启动原生桌面事件循环。"""
    root = tk.Tk()
    TicketWindow(root, desk)
    root.mainloop()
