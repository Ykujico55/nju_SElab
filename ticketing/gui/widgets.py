"""桌面页面共用的表格、输入框和模态窗口。"""

import tkinter as tk
from tkinter import ttk

from ticketing.core import RuleError

NAVY = "#182c48"
BLUE = "#345bd7"
INK = "#1b2e48"
MUTED = "#576b82"
PAPER = "#ffffff"
LINE = "#d4dfeb"
SOFT = "#eff4fa"
FONT = "Microsoft YaHei UI"


def styling(root):
    """沿用实验二的深蓝导航和蓝色主操作。"""
    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*Label.Font", (FONT, 10))
    root.option_add("*Button.Font", (FONT, 10))
    style.configure(".", font=(FONT, 10), background=PAPER, foreground=INK)
    style.configure("TFrame", background=PAPER)
    style.configure("TLabel", background=PAPER)
    style.configure("Heading.TLabel", font=(FONT, 15, "bold"))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Error.TLabel", foreground="#a33432")
    style.configure(
        "TButton",
        background=SOFT,
        padding=(11, 6),
        borderwidth=0,
        focuscolor=BLUE,
    )
    style.map(
        "TButton",
        background=[("active", "#dfe8f4")],
        foreground=[("disabled", "#8592a0")],
    )
    style.configure("Primary.TButton", background=BLUE, foreground=PAPER)
    style.map(
        "Primary.TButton",
        background=[("disabled", "#dce3ef"), ("active", "#294bb6")],
        foreground=[("disabled", "#6b7889"), ("!disabled", PAPER)],
    )
    style.configure(
        "TEntry", fieldbackground=PAPER, bordercolor=LINE, padding=(5, 4)
    )
    style.configure("TCombobox", padding=4, bordercolor=LINE)
    style.map("TCombobox", fieldbackground=[("readonly", PAPER)])
    row_height = max(29, int(root.winfo_fpixels("1p") * 22))
    style.configure(
        "Treeview",
        background=PAPER,
        fieldbackground=PAPER,
        rowheight=row_height,
        bordercolor=LINE,
        borderwidth=1,
    )
    style.map(
        "Treeview",
        background=[("selected", "#dce7ff")],
        foreground=[("selected", "#193a87")],
    )
    style.configure(
        "Treeview.Heading",
        background=SOFT,
        foreground=MUTED,
        font=(FONT, 9, "bold"),
        padding=(4, 6),
        relief="flat",
    )


def bar(parent):
    frame = ttk.Frame(parent)
    frame.pack(fill="x", pady=(5, 5))
    return frame


def button(parent, text, command, *, primary=False):
    item = ttk.Button(
        parent,
        text=text,
        width=-6,
        command=command,
        style="Primary.TButton" if primary else "TButton",
    )
    item.pack(side="left", padx=(0, 5))
    return item


def enable(widget, allowed):
    widget.state(["!disabled"] if allowed else ["disabled"])


def field_line(parent, label, variable, width):
    """一行筛选栏中的有标签输入框。"""
    ttk.Label(parent, text=label).pack(side="left", padx=(0, 4))
    item = ttk.Entry(parent, textvariable=variable, width=width)
    item.pack(side="left", padx=(0, 10))
    return item


class TableScroll(ttk.Scrollbar):
    """表格装不下所有行或列时显示滚动条。"""

    def set(self, first, last):
        if float(first) <= 0 and float(last) >= 1:
            self.grid_remove()
        else:
            self.grid()
        super().set(first, last)


class Table(ttk.Frame):
    """将每行与原记录关联，操作直接使用选中行。"""

    def __init__(
        self, parent, columns, *, height=5, on_select=None, empty="暂无记录"
    ):
        super().__init__(parent)
        self.records = []
        names = [label for label, _ in columns]
        self.tree = ttk.Treeview(
            self,
            columns=names,
            show="headings",
            height=height,
            selectmode="browse",
        )
        for label, width in columns:
            self.tree.heading(label, text=label, anchor="w")
            self.tree.column(
                label, width=width, minwidth=min(width, 65), anchor="w"
            )
        yscroll = TableScroll(self, orient="vertical", command=self.tree.yview)
        xscroll = TableScroll(
            self, orient="horizontal", command=self.tree.xview
        )
        self.tree.configure(
            yscrollcommand=yscroll.set, xscrollcommand=xscroll.set
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.empty = ttk.Label(self.tree, text=empty, style="Muted.TLabel")
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda _: on_select())

    def fill(self, records, display, *, index=0, keep=None):
        previous = self.current()
        self.tree.delete(*self.tree.get_children())
        self.records = list(records)
        for i, record in enumerate(self.records):
            self.tree.insert("", "end", iid=str(i), values=display(record))
            if keep and previous is not None and record[keep] == previous[keep]:
                index = i
        if self.records:
            self.empty.place_forget()
            self.select(min(max(0, index), len(self.records) - 1))
        else:
            self.empty.place(relx=0.5, rely=0.6, anchor="center")

    def select(self, index):
        iid = str(index)
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)

    def index(self):
        items = self.tree.selection()
        return int(items[0]) if items else None

    def current(self):
        index = self.index()
        return self.records[index] if index is not None else None

    def require(self):
        row = self.current()
        if row is None:
            raise RuleError("请先在列表中选择一行。")
        return row


class Readout(ttk.Frame):
    """可复制、可滚动的详情文本。"""

    def __init__(self, parent, height=5):
        super().__init__(parent)
        self.text = tk.Text(
            self,
            height=height,
            width=10,
            wrap="word",
            background=SOFT,
            foreground=INK,
            relief="flat",
            padx=10,
            pady=7,
            font=(FONT, 10),
            state="disabled",
        )
        scroll = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)

    def write(self, value):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.configure(state="disabled")


class Dialog(tk.Toplevel):
    """打开子表单时保留外层编辑窗口及其输入。"""

    def __init__(self, parent, title):
        owner = parent.winfo_toplevel()
        super().__init__(owner)
        self.title(title)
        self.transient(owner)
        self.configure(background=PAPER)
        self.body = ttk.Frame(self, padding=16)
        self.body.pack(fill="both", expand=True)
        self.previous_grab = self.grab_current()
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _: self.close())
        self.after_idle(self.center)

    def center(self):
        owner = self.master
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        x = owner.winfo_rootx() + (owner.winfo_width() - width) // 2
        y = owner.winfo_rooty() + (owner.winfo_height() - height) // 2
        self.geometry(
            f"+{max(0, min(x, self.winfo_screenwidth() - width))}"
            f"+{max(0, min(y, self.winfo_screenheight() - height - 60))}"
        )

    def close(self):
        self.destroy()
        if self.previous_grab and self.previous_grab.winfo_exists():
            self.previous_grab.grab_set()


class Form(Dialog):
    """收集一组输入。校验失败时原值留在窗口中供修改。"""

    def __init__(
        self,
        parent,
        title,
        fields,
        submit,
        *,
        choices=None,
        secret=None,
        hint="",
        accept="确定",
    ):
        super().__init__(parent, title)
        self.values = {}
        self.submit = submit
        grid = ttk.Frame(self.body)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        for i, (label, default) in enumerate(fields):
            ttk.Label(grid, text=label).grid(
                row=i, column=0, sticky="w", padx=(0, 12), pady=4
            )
            var = tk.StringVar(grid, value=default)
            self.values[label] = var
            if choices and label in choices:
                field = ttk.Combobox(
                    grid,
                    textvariable=var,
                    state="readonly",
                    values=choices[label],
                    width=32,
                )
            else:
                field = ttk.Entry(
                    grid,
                    textvariable=var,
                    width=35,
                    show="*" if label == secret else "",
                )
            field.grid(row=i, column=1, sticky="ew", pady=4)
            if i == 0 or label == secret:
                field.focus_set()
        if hint:
            ttk.Label(
                self.body, text=hint, style="Muted.TLabel", wraplength=380
            ).pack(anchor="w", pady=(4, 0))
        self.error = tk.StringVar(self)
        ttk.Label(
            self.body,
            textvariable=self.error,
            style="Error.TLabel",
            wraplength=380,
        ).pack(anchor="w")
        actions = bar(self.body)
        self.accept_button = button(actions, accept, self.accept, primary=True)
        button(actions, "取消", self.close)
        self.bind("<Return>", lambda _: self.accept())

    def accept(self):
        try:
            self.submit({k: v.get().strip() for k, v in self.values.items()})
        except RuleError as exc:
            self.error.set(str(exc))
            return
        self.close()


class Page(ttk.Frame):
    """显示在主窗口里的角色工作区。"""

    def __init__(self, app):
        super().__init__(app.content)
        self.app = app
        self.desk = app.desk
        self.run = app.desk.run
