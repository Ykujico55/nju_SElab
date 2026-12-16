"""用真实 SQLite 文件贯穿组织认证、发布、购买、递补、核销和名单导出。"""

import csv
import io
import tempfile
import unittest
from pathlib import Path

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


class TicketFlowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "flow.sqlite3"
        self.now = 1_800_000_000
        self.desk = Desk(self.path, lambda: self.now)
        self.addCleanup(lambda: self.desk.close())

    def login(self, name):
        self.desk.login(name, DEMO_PASSWORD)

    def check_inventory(self, expected):
        row = self.desk.run(bookings.offer_for, self.paid["id"])
        actual = tuple(
            row[key] for key in ("remaining", "held", "occupied", "frozen")
        )
        self.assertEqual(actual, expected)
        self.assertEqual(sum(actual), row["capacity"])

    def test_paid_ticket_from_application_to_roster(self):
        self.login("xinghe_org")
        app = self.desk.run(organizations.apply, "场地登记材料")
        self.login("admin")
        self.assertEqual(
            self.desk.run(organizations.review, app, True), "已通过"
        )
        self.login("xinghe_org")
        plan = example.workshop(self.now)
        event = self.desk.run(catalog.save, plan)
        version = self.desk.run(catalog.submit, event)
        self.assertEqual(self.desk.run(catalog.search), [])
        self.login("admin")
        self.desk.run(catalog.review, event, version, True)
        self.login("xinghe_org")
        self.desk.run(operations.grant, event, "staff01")
        self.desk.logout()
        self.paid = self.desk.run(catalog.details, event)[1][1]
        self.now = self.paid["opens"]
        ticket = self.paid["id"]
        self.check_inventory((1, 0, 0, 0))

        self.login("lin")
        order = self.desk.run(bookings.register, ticket, request_key="flow-1")
        same = self.desk.run(bookings.register, ticket, request_key="flow-1")
        self.assertEqual(same, order)
        self.check_inventory((0, 1, 0, 0))
        old_code = self.desk.run(bookings.pay, order)
        self.check_inventory((0, 0, 1, 0))
        self.login("chen")
        with self.assertRaisesRegex(RuleError, "售罄"):
            self.desk.run(bookings.register, ticket)
        self.desk.run(bookings.join_waiting, ticket)
        self.login("lin")
        self.assertEqual(self.desk.run(bookings.cancel, order), "已退款")
        self.assertEqual(
            [
                (r["kind"], r["cents"])
                for r in self.desk.run(bookings.transactions, order)
            ],
            [("付款", 3000), ("退款", 3000)],
        )
        self.check_inventory((0, 0, 0, 1))

        # 冻结期间关闭并重开数据库。推进的是业务时钟，无需等待两分钟。
        self.desk.close()
        self.now += 119
        self.desk = Desk(self.path, lambda: self.now)
        self.assertFalse(self.desk.is_new)
        self.login("chen")
        self.assertEqual(
            self.desk.run(bookings.my_waiting)[0]["state"], "排队中"
        )
        self.check_inventory((0, 0, 0, 1))
        self.now += 1
        (promoted,) = self.desk.run(bookings.wallet)
        self.assertEqual(promoted["deadline"], self.now + 300)
        self.check_inventory((0, 1, 0, 0))
        code = self.desk.run(bookings.pay, promoted["id"])
        self.assertNotEqual(old_code, code)
        self.login("staff01")
        self.now = self.paid["starts"]
        session = self.paid["session_id"]
        with self.assertRaisesRegex(RuleError, "失效"):
            self.desk.run(operations.check_in, session, old_code)
        self.assertEqual(
            self.desk.run(operations.check_in, session, code), "普通票"
        )
        with self.assertRaisesRegex(RuleError, "已使用"):
            self.desk.run(operations.check_in, session, code)
        self.check_inventory((0, 0, 1, 0))
        self.login("xinghe_org")
        data = self.desk.run(reports.roster, event, session, ticket)
        header, refunded, entered = list(csv.reader(io.StringIO(data)))
        self.assertEqual(len(header), 9)
        self.assertEqual(len(refunded), len(entered))
        self.assertEqual(len(entered), 9)
        self.assertEqual((refunded[3], refunded[6]), ("lin", "已退款"))
        self.assertEqual((entered[3], entered[6]), ("chen", "已签到"))
        self.assertTrue(entered[8])
        self.assertEqual(
            len(self.desk.run(reports.audit, event, action="核销")), 1
        )
