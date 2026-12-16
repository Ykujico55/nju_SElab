"""通过真实 Tk 控件验证跨角色流程。原生确认框与保存位置由测试代选。"""

import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ticketing import catalog, example
from ticketing.core import DEMO_PASSWORD, show_time
from ticketing.desk import Desk

try:
    import tkinter as tk
    from tkinter import ttk

    from ticketing.gui.app import TicketWindow
except ImportError:
    tk = None


@unittest.skipIf(tk is None, "当前 Python 未安装 Tk")
class DesktopTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"需要图形桌面：{exc}")
        self.addCleanup(self.root.destroy)
        self.now = 1_800_000_000
        self.desk = Desk(":memory:", lambda: self.now)
        self.addCleanup(self.desk.close)
        example.seed(self.desk)
        self.app = TicketWindow(self.root, self.desk)
        self.root.geometry("+20+20")
        self.errors = []
        self.root.report_callback_exception = (
            lambda typ, exc, tb: self.errors.append(exc)
        )
        yes = patch("tkinter.messagebox.askyesno", return_value=True)
        yes.start()
        self.addCleanup(yes.stop)
        self.root.update()

    def tick(self):
        self.root.update()
        if self.errors:
            raise self.errors.pop(0)

    def tap(self, label, parent=None):
        """查找当前窗口的可见操作，像用户一样点击。"""
        parent = parent or self.root.grab_current() or self.root
        queue = [parent]
        while queue:
            item = queue.pop(0)
            if (
                isinstance(item, (ttk.Button, tk.Button))
                and item.cget("text") == label
            ):
                self.assertTrue(item.winfo_ismapped(), label)
                self.assertNotEqual(str(item.cget("state")), "disabled", label)
                if isinstance(item, ttk.Button):
                    self.assertFalse(item.instate(["disabled"]), label)
                item.invoke()
                self.tick()
                return
            queue.extend(
                w
                for w in item.winfo_children()
                if not isinstance(w, tk.Toplevel)
            )
        self.fail(f"未找到按钮 {label}")

    def form(self, title, values=None):
        dialog = self.root.grab_current()
        self.assertEqual(dialog.title(), title)
        for label, value in (values or {}).items():
            dialog.values[label].set(value)
        dialog.accept_button.invoke()
        self.tick()

    def login(self, username):
        if self.desk.actor:
            self.tap("退出登录")
        self.tap("登录演示账号")
        dialog = self.root.grab_current()
        combo = next(
            w
            for f in dialog.body.winfo_children()
            for w in f.winfo_children()
            if isinstance(w, ttk.Combobox)
        )
        label = next(
            v for v in combo.cget("values") if v.split(" · ")[0] == username
        )
        self.form("登录演示账号", {"账号": label, "口令": DEMO_PASSWORD})
        self.assertEqual(self.desk.actor.username, username)

    def select(self, table, index):
        table.select(index)
        self.tick()

    def book(self, index, *, waiting=False, identity=None):
        page = self.app.page
        self.select(page.offers, index)
        self.tap("加入候补" if waiting else "报名")
        self.form("加入候补" if waiting else "确认报名", identity)

    def readout(self):
        return self.app.page.detail.text.get("1.0", "end")

    def test_paid_waitlist_refund_and_promotion(self):
        self.login("lin")
        page = self.app.page
        self.root.geometry("880x600")
        self.tick()
        self.assertTrue(page.book.winfo_ismapped())
        self.assertGreaterEqual(page.book.winfo_height(), 23)
        page.keyword.set("没有这个工作坊")
        self.tap("查询")
        self.assertFalse(page.events.records)
        self.tap("清空")
        self.assertEqual(len(page.offers.records), 3)
        self.select(page.offers, 1)
        self.tap("刷新")
        self.assertEqual(page.offers.require()["name"], "普通票")
        self.book(1)
        self.assertIn("待支付", self.readout())
        self.tap("模拟付款")
        self.assertIn("入场凭证", self.readout())
        self.login("chen")
        self.assertEqual(self.app.page.offers.records[1]["remaining"], 0)
        self.book(1, waiting=True)
        self.assertEqual(self.app.page.table.current()["position"], 1)
        self.tap("退出候补")
        self.assertEqual(self.app.page.table.current()["state"], "已退出")
        self.tap("发现活动")
        self.book(1, waiting=True)
        self.login("lin")
        self.tap("我的票夹")
        self.tap("取消报名 / 退票")
        self.assertIn("付款  30.00 元", self.readout())
        self.assertIn("退款  30.00 元", self.readout())
        self.login("chen")
        self.tap("候补记录")
        self.now += 119
        self.tap("刷新")
        self.assertEqual(self.app.page.table.current()["state"], "排队中")
        self.now += 1
        self.tap("刷新")
        self.assertEqual(self.app.page.table.current()["state"], "已递补")
        self.tap("查看我的票夹")
        self.assertEqual(
            self.app.page.orders.current()["deadline"], self.now + 300
        )
        self.tap("消息")
        self.assertIn("候补递补", self.readout())

    def test_draft_revision_review_and_named_booking(self):
        self.login("xinghe_org")
        self.tap("新建活动")
        editor = self.root.grab_current()
        for key, value in (
            ("title", "印章课堂"),
            ("place", "美术教室"),
            ("description", "体验篆刻"),
            ("proof", "场地预约单"),
        ):
            editor.fields[key].set(value)
        editor.named.set(True)
        for label in ("上午场", "下午场"):
            self.tap("添加场次")
            self.form("添加场次", {"场次名称": label})
            self.tap("添加票种")
            self.form("添加票种", {"票种名称": "体验票", "票种配额": "3"})
        self.tap("添加票种")
        self.form(
            "添加票种",
            {"票种名称": "材料票", "票价（元）": "10.50", "票种配额": "12"},
        )
        self.tap("保存草稿")
        self.assertIn("超过场次容量", editor.error.get())
        editor.edit_ticket.invoke()
        self.tick()
        self.form("修改票种", {"票种配额": "2"})
        self.tap("保存草稿")
        self.tap("提交审核")
        self.tap("撤回送审")
        self.tap("提交审核")
        self.login("admin")
        self.tap("驳回版本")
        self.form("驳回版本", {"审核意见": "补场地章"})
        self.login("xinghe_org")
        self.tap("修订草稿")
        self.root.grab_current().fields["proof"].set("含场地章的预约单")
        self.tap("保存草稿")
        self.tap("提交审核")
        self.login("admin")
        self.tap("通过版本")
        self.form("通过版本")
        self.assertEqual(self.app.page.table.current()["state"], "已发布")
        self.tap("版本历史")
        dialog = self.root.grab_current()
        self.assertEqual(
            [r["state"] for r in dialog.table.records], ["已驳回", "已发布"]
        )
        self.assertIn("含场地章", dialog.detail.text.get("1.0", "end"))
        self.tap("关闭")
        self.now += catalog.DAY
        self.login("lin")
        self.app.page.keyword.set("印章")
        self.tap("查询")
        self.assertEqual(
            [r["name"] for r in self.app.page.offers.records],
            ["体验票", "体验票", "材料票"],
        )
        self.book(
            0, identity={"姓名": "虚构姓名", "证件号码": "000000000000001234"}
        )
        self.assertIn("证件尾号 1234", self.readout())

    def test_certification_and_role_navigation(self):
        self.tap("登录演示账号")
        self.form("登录演示账号", {"口令": "wrong"})
        self.assertIn("口令错误", self.root.grab_current().error.get())
        self.tap("取消")
        self.login("qinglan_org")
        self.assertFalse(self.app.page.table.records)
        self.tap("组织认证")
        self.tap("提交 / 补交材料")
        self.form("提交组织证明", {"证明材料": "社团登记"})
        self.login("admin")
        self.tap("组织认证")
        key = self.app.page.table.current()["id"]
        self.tap("驳回认证")
        self.form("驳回认证", {"审核意见": "补登记章"})
        self.login("qinglan_org")
        self.tap("组织认证")
        self.assertIn("补登记章", self.readout())
        self.tap("提交 / 补交材料")
        self.form("提交组织证明", {"证明材料": "盖章登记"})
        self.login("admin")
        self.tap("组织认证")
        self.assertEqual(self.app.page.table.current()["id"], key)
        self.tap("通过认证")
        self.form("通过认证")
        self.login("qinglan_org")
        self.tap("新建活动")
        self.tap("取消")
        self.login("staff01")
        self.assertEqual(set(self.app.links), {"场次验票", "发现活动"})

    def test_inventory_export_authorization_and_check_in(self):
        self.login("lin")
        self.book(0)
        code = self.app.page.orders.current()["credential"]
        self.tap("发现活动")
        self.book(1)
        self.tap("模拟付款")
        self.login("xinghe_org")
        self.tap("库存与名单")
        inventory = self.root.grab_current()
        self.select(inventory.sessions, 1)
        self.assertEqual(inventory.sessions.require()[0]["unallocated"], 1)
        self.assertEqual(inventory.offers.require()["occupied"], 1)
        self.tap("导出名单 CSV")
        dialog = self.root.grab_current()
        scope = "所选票种 · 下午共创场 / 普通票"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "名单.csv"
            with patch(
                "tkinter.filedialog.asksaveasfilename", return_value=str(output)
            ):
                self.form(dialog.title(), {"范围": scope, "报名状态": "已报名"})
            with output.open(encoding="utf-8-sig", newline="") as source:
                rows = list(csv.reader(source))
            self.assertEqual(
                (len(rows), len(rows[0]), rows[1][2]), (2, 9, "普通票")
            )
        self.tap("按范围取消")
        self.form("取消指定范围", {"范围": scope, "取消原因": "材料缺货"})
        self.assertIn("处理 1 笔报名", str(inventory.feedback.cget("text")))
        self.tap("关闭")
        self.tap("检票授权")
        self.tap("撤销权限")
        self.tap("关闭")
        self.login("staff01")
        self.assertFalse(self.app.page.table.records)
        self.login("xinghe_org")
        self.tap("检票授权")
        self.tap("授予权限")
        self.tap("关闭")
        self.login("staff01")
        self.now = self.app.page.table.current()["starts"]
        self.tap("刷新")
        self.app.page.code.set(code)
        self.tap("核销所选场次")
        self.assertIn("核销成功", self.app.status.get())
        self.assertEqual(self.app.page.code.get(), "")
        self.app.page.code.set(code)
        self.root.report_callback_exception = self.app.callback_error
        with patch("tkinter.messagebox.showwarning") as warning:
            self.tap("核销所选场次")
        self.assertIn(show_time(self.now), warning.call_args.args[1])
        self.login("lin")
        self.tap("我的票夹")
        self.assertEqual(
            [r["state"] for r in self.app.page.orders.records],
            ["已退款", "已签到"],
        )
        self.login("admin")
        self.tap("操作日志")
        self.app.page.action.set("核销")
        self.tap("查询")
        self.assertEqual(
            [r["username"] for r in self.app.page.table.records], ["staff01"]
        )

    def test_refresh_targets_current_page_and_bad_end_date_is_reported(self):
        self.login("lin")
        self.tap("我的票夹")
        wallet = self.app.page
        with patch.object(wallet, "refresh", wraps=wallet.refresh) as refresh:
            self.tap("刷新")
            refresh.assert_called_once_with()
        self.tap("发现活动")
        page = self.app.page
        page.end.set("9999-12-31")
        self.root.report_callback_exception = self.app.callback_error
        with patch("tkinter.messagebox.showwarning") as warning:
            self.tap("查询")
            warning.assert_called_once()
            self.assertIn("日期", warning.call_args.args[1])
        self.assertEqual(page.end.get(), "9999-12-31")
        self.tap("清空")
        self.assertEqual(len(page.events.records), 1)
