"""直接调用活动业务接口，绕过表单后仍应满足人数、金额和分页约束。"""

import unittest

from ticketing import catalog, example
from ticketing.core import DEMO_PASSWORD, RuleError
from ticketing.desk import Desk


class PlanValidationTest(unittest.TestCase):
    def setUp(self):
        self.plan = example.workshop(1_800_000_000)
        self.session = self.plan.sessions[0]
        self.ticket = self.session.tickets[0]

    def test_fractional_ticket_cannot_be_sold(self):
        self.ticket.capacity = 1.5
        with self.assertRaises(RuleError):
            catalog.validate(self.plan)

    def test_limit_is_a_positive_integer(self):
        for limit in (0, -1, 1.5, True, 2**63):
            self.session.person_limit = limit
            with self.subTest(limit=limit), self.assertRaises(RuleError):
                catalog.validate(self.plan)

    def test_fractional_session_capacity(self):
        self.session.capacity = 4.5
        with self.assertRaises(RuleError):
            catalog.validate(self.plan)

    def test_ticket_price_is_whole_cents(self):
        for cents in (-1, 0.5, 2**63):
            self.ticket.cents = cents
            with self.subTest(cents=cents), self.assertRaises(RuleError):
                catalog.validate(self.plan)

    def test_exact_capacity_and_zero_price(self):
        self.ticket.capacity = self.session.capacity
        self.ticket.cents = 0
        catalog.validate(self.plan)


class CatalogStorageTest(unittest.TestCase):
    def setUp(self):
        self.desk = Desk(":memory:", lambda: 1_800_000_000)
        self.addCleanup(self.desk.close)

    def test_bad_revision_keeps_original_inventory(self):
        example.certify_organizer(self.desk)
        plan = example.workshop(self.desk.now + catalog.DAY)
        event_id = example.publish_example(self.desk, plan)
        self.desk.login("xinghe_org", DEMO_PASSWORD)
        version, draft = self.desk.run(catalog.editable_plan, event_id)
        draft.sessions[0].tickets[0].capacity = 1.5
        with self.assertRaises(RuleError):
            self.desk.run(catalog.save, draft, event_id, version["id"])
        current, offers = self.desk.run(catalog.details, event_id)
        self.assertEqual(current["id"], version["id"])
        self.assertEqual(offers[0]["remaining"], 2)
        self.assertEqual(len(self.desk.run(catalog.history, event_id)), 1)

    def test_last_page_with_storable_offset(self):
        last = (2**63 - 1) // catalog.PAGE_SIZE + 1
        self.assertEqual(self.desk.run(catalog.search, page=last), [])

    def test_invalid_page_reports_rule_error(self):
        overflow = (2**63 - 1) // catalog.PAGE_SIZE + 2
        for page in (0, 1.01, overflow):
            with self.subTest(page=page), self.assertRaises(RuleError):
                self.desk.run(catalog.search, page=page)
