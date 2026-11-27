"""核对实验二已确认的业务规则及相邻的票务状态。"""

import csv
import io
import unittest

from ticketing import (
    bookings,
    catalog,
    example,
    operations,
    organizations,
    reports,
)
from ticketing.core import DEMO_PASSWORD, RuleError
from ticketing.desk import Desk


class TicketingTest(unittest.TestCase):
    """每个用例从同一份双场次配置和一个独立数据库开始。"""

    def setUp(self):
        self.sale = 1_800_000_000
        self.now = self.sale - 20 * catalog.DAY
        self.desk = Desk(":memory:", lambda: self.now)
        self.addCleanup(self.desk.close)
        self.run_action = self.desk.run
        example.certify_organizer(self.desk)
        self.plan = example.workshop(self.sale)
        self.event = example.publish_example(self.desk, self.plan)
        _, offers = self.run_action(catalog.details, self.event)
        self.free, self.paid, self.material = offers

    def login(self, username):
        self.desk.login(username, DEMO_PASSWORD)

    def open_sales(self):
        self.now = self.paid["opens"]

    def inventory(self, ticket):
        return self.run_action(bookings.offer_for, ticket["id"])

    def test_fixed_role_and_object_permissions(self):
        self.open_sales()
        self.login("admin")
        with self.assertRaisesRegex(RuleError, "权限"):
            self.run_action(bookings.register, self.free["id"])
        self.login("qinglan_org")
        with self.assertRaisesRegex(RuleError, "本组织"):
            self.run_action(reports.roster, self.event)
        self.login("staff01")
        with self.assertRaisesRegex(RuleError, "权限"):
            self.run_action(reports.audit)
        self.login("lin")
        order = self.run_action(bookings.register, self.paid["id"])
        self.login("chen")
        with self.assertRaises(RuleError):
            self.run_action(bookings.pay, order)

    def test_exact_review_and_whole_version_lock(self):
        self.login("xinghe_org")
        previous, revised = self.run_action(catalog.editable_plan, self.event)
        revised.place = "新活动室"
        self.run_action(catalog.save, revised, self.event, previous["id"])
        self.assertFalse(self.run_action(catalog.search))
        new_id = self.run_action(catalog.submit, self.event)
        with self.assertRaisesRegex(RuleError, "撤回"):
            self.run_action(catalog.editable_plan, self.event)
        self.login("admin")
        with self.assertRaisesRegex(RuleError, "版本"):
            self.run_action(catalog.review, self.event, previous["id"], True)
        self.run_action(catalog.review, self.event, new_id, False, "补证明")
        self.login("xinghe_org")
        old, revised = self.run_action(catalog.editable_plan, self.event)
        self.assertEqual(old["reason"], "补证明")
        revised.proof = "已补齐证明"
        self.run_action(catalog.save, revised, self.event, old["id"])
        new_id = self.run_action(catalog.submit, self.event)
        self.login("admin")
        self.run_action(catalog.review, self.event, new_id, True)
        self.login("xinghe_org")
        self.now = self.sale
        self.assertLess(self.now, self.paid["opens"])
        with self.assertRaisesRegex(RuleError, "整版已锁定"):
            self.run_action(catalog.editable_plan, self.event)
        self.assertEqual(len(self.run_action(catalog.history, self.event)), 3)

    def test_capacity_validation_preserves_published_version(self):
        self.login("xinghe_org")
        previous, revised = self.run_action(catalog.editable_plan, self.event)
        revised.sessions[1].tickets[0].capacity = 10
        with self.assertRaisesRegex(RuleError, "超过场次容量"):
            self.run_action(catalog.save, revised, self.event, previous["id"])
        version, _ = self.run_action(catalog.details, self.event)
        self.assertEqual(version["id"], previous["id"])

    def test_named_limit_request_replay_and_csv(self):
        self.plan.named = True
        event_id = example.publish_example(self.desk, self.plan)
        _, offers = self.run_action(catalog.details, event_id)
        _, paid, material = offers
        self.open_sales()
        self.login("lin")
        identity = ("演示甲", "000000000000001234")
        args = paid["id"], *identity, "demo-001"
        order = self.run_action(bookings.register, *args)
        self.assertEqual(order, self.run_action(bookings.register, *args))
        with self.assertRaisesRegex(RuleError, "请求编号"):
            self.run_action(
                bookings.register, material["id"], *identity, "demo-001"
            )
        with self.assertRaisesRegex(RuleError, "限购"):
            self.run_action(bookings.register, material["id"], *identity)
        self.login("chen")
        with self.assertRaisesRegex(RuleError, "限购"):
            self.run_action(bookings.register, material["id"], *identity)
        self.login("xinghe_org")
        data = self.run_action(
            reports.roster, event_id, paid["session_id"], paid["id"], "待支付"
        )
        rows = list(csv.reader(io.StringIO(data)))
        self.assertEqual(tuple(rows[0]), reports.CSV_FIELDS)
        self.assertEqual(
            rows[1][3:7], ["lin", "演示甲", "*" * 14 + "1234", "待支付"]
        )
        self.assertNotIn(identity[1], data)
        empty = self.run_action(
            reports.roster, event_id, ticket_id=material["id"]
        )
        self.assertEqual(len(empty.splitlines()), 1)

    def test_refund_freeze_then_fifo_with_five_minute_window(self):
        self.open_sales()
        self.login("lin")
        order = self.run_action(bookings.register, self.paid["id"])
        code = self.run_action(bookings.pay, order)
        self.assertEqual(self.run_action(bookings.pay, order), code)
        for user in ("chen", "zhou"):
            self.login(user)
            self.run_action(bookings.join_waiting, self.paid["id"])
        self.login("lin")
        self.assertEqual(self.run_action(bookings.cancel, order), "已退款")
        self.run_action(bookings.cancel, order)
        money_rows = self.run_action(bookings.transactions, order)
        self.assertEqual(
            [(r["kind"], r["cents"]) for r in money_rows],
            [("付款", 3000), ("退款", 3000)],
        )
        self.now += 119
        self.assertEqual(self.inventory(self.paid)["frozen"], 1)
        self.login("chen")
        self.assertEqual(self.run_action(bookings.my_waiting)[0]["position"], 1)
        self.now += 1
        first = self.run_action(bookings.wallet)[0]
        self.assertEqual(first["deadline"], self.now + 300)
        self.assertEqual(self.inventory(self.paid)["held"], 1)
        self.now = first["deadline"]
        with self.assertRaisesRegex(RuleError, "过期"):
            self.run_action(bookings.pay, first["id"])
        self.login("zhou")
        second = self.run_action(bookings.wallet)[0]
        self.assertEqual(second["state"], "待支付")
        self.assertEqual(second["deadline"], self.now + 300)

    def test_deadline_clipped_at_sales_close_and_no_charge(self):
        self.now = self.paid["closes"] - 20
        self.login("lin")
        order = self.run_action(bookings.register, self.paid["id"])
        self.assertEqual(
            self.run_action(bookings.owned, order)["deadline"],
            self.paid["closes"],
        )
        self.login("chen")
        self.run_action(bookings.join_waiting, self.paid["id"])
        self.login("lin")
        self.run_action(bookings.cancel, order)
        self.login("chen")
        promoted = self.run_action(bookings.wallet)[0]
        self.assertEqual(promoted["deadline"], self.paid["closes"])
        self.now = self.paid["closes"]
        with self.assertRaisesRegex(RuleError, "过期"):
            self.run_action(bookings.pay, promoted["id"])
        self.assertFalse(self.run_action(bookings.transactions, promoted["id"]))
        self.assertEqual(self.inventory(self.paid)["remaining"], 1)

    def test_free_cancellation_and_free_promotion(self):
        self.open_sales()
        self.login("lin")
        order = self.run_action(bookings.register, self.free["id"])
        self.login("chen")
        self.run_action(bookings.register, self.free["id"])
        self.login("zhou")
        self.run_action(bookings.join_waiting, self.free["id"])
        self.login("lin")
        self.run_action(bookings.cancel, order)
        self.assertFalse(self.run_action(bookings.transactions, order))
        self.now += 120
        self.login("zhou")
        promoted = self.run_action(bookings.wallet)[0]
        self.assertEqual(promoted["state"], "已报名")
        self.assertTrue(promoted["credential"])

    def test_checkin_grant_window_duplicate_and_absence(self):
        self.open_sales()
        self.login("lin")
        order = self.run_action(bookings.register, self.free["id"])
        code = self.run_action(bookings.owned, order)["credential"]
        self.login("chen")
        self.run_action(bookings.register, self.free["id"])
        session = self.free["session_id"]
        self.login("staff01")
        with self.assertRaisesRegex(RuleError, "时间"):
            self.run_action(operations.check_in, session, code)
        self.now = self.free["starts"]
        self.login("xinghe_org")
        self.run_action(operations.grant, self.event, "staff01", False)
        self.login("staff01")
        with self.assertRaisesRegex(RuleError, "授权"):
            self.run_action(operations.check_in, session, code)
        self.login("xinghe_org")
        self.run_action(operations.grant, self.event, "staff01")
        self.login("staff01")
        self.run_action(operations.check_in, session, code)
        with self.assertRaisesRegex(RuleError, "已使用"):
            self.run_action(operations.check_in, session, code)
        self.now = self.free["ends"]
        item = self.inventory(self.free)
        self.assertEqual(
            (item["occupied"], item["checked"], item["absent"]), (2, 1, 1)
        )

    def test_cancel_one_ticket_preserves_sibling(self):
        self.open_sales()
        self.login("lin")
        order = self.run_action(bookings.register, self.paid["id"])
        self.run_action(bookings.pay, order)
        self.login("chen")
        self.run_action(bookings.join_waiting, self.paid["id"])
        self.login("xinghe_org")
        args = self.event, "票种", self.paid["id"], "材料不足"
        self.assertEqual(self.run_action(operations.cancel_scope, *args), 1)
        self.assertEqual(self.run_action(operations.cancel_scope, *args), 0)
        self.login("chen")
        self.assertEqual(
            self.run_action(bookings.my_waiting)[0]["state"], "已结束"
        )
        self.run_action(bookings.register, self.material["id"])
        self.login("lin")
        self.assertEqual(
            self.run_action(bookings.owned, order)["state"], "已退款"
        )

    def test_organization_resubmission_and_seven_day_expiry(self):
        self.login("qinglan_org")
        first = self.run_action(organizations.apply, "登记材料")
        self.login("admin")
        self.run_action(organizations.review, first, False, "缺证明")
        self.login("qinglan_org")
        self.assertEqual(
            self.run_action(organizations.apply, "补交材料"), first
        )
        self.login("admin")
        self.run_action(organizations.review, first, False, "缺公章")
        self.now += 7 * catalog.DAY
        self.login("qinglan_org")
        second = self.run_action(organizations.apply, "重新申请")
        self.assertNotEqual(first, second)
        self.assertEqual(
            self.run_action(organizations.applications)[1]["state"], "已关闭"
        )

    def test_public_search_intersects_on_same_session(self):
        self.now = self.sale
        result = self.run_action(
            catalog.search,
            "创作",
            "活动中心",
            self.free["starts"],
            self.free["ends"],
            True,
        )
        self.assertEqual([r["event_id"] for r in result], [self.event])
        afternoon = self.run_action(
            catalog.search,
            "创作",
            "活动中心",
            self.paid["starts"],
            self.paid["ends"],
            True,
        )
        self.assertFalse(afternoon)
        self.assertFalse(self.run_action(catalog.search, page=2))
