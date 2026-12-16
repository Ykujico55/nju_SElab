"""表单转换的单元测试。命令行和桌面窗口都调用这四个函数。"""

import unittest
from datetime import datetime
from unittest.mock import patch

from ticketing import inputs
from ticketing.core import RuleError

MAX_INTEGER = 2**63 - 1


class PriceTest(unittest.TestCase):
    """以整数分计价，不允许悄悄舍入或溢出。"""

    def test_zero_means_free(self):
        self.assertEqual(inputs.cents("0"), 0)

    def test_full_yuan(self):
        self.assertEqual(inputs.cents("30"), 3000)

    def test_one_decimal_place(self):
        self.assertEqual(inputs.cents("2.5"), 250)

    def test_smallest_unit(self):
        self.assertEqual(inputs.cents("0.01"), 1)

    def test_no_integer_part(self):
        self.assertEqual(inputs.cents(".50"), 50)

    def test_whitespace_and_leading_zeroes(self):
        self.assertEqual(inputs.cents("  0003.04  "), 304)

    def test_non_numeric_input(self):
        for text in ("", " ", "三元", ".", "1,00", "2..3", "1_9"):
            with self.subTest(text=text), self.assertRaises(RuleError):
                inputs.cents(text)

    def test_negative_amount(self):
        with self.assertRaises(RuleError):
            inputs.cents("-0.01")

    def test_extra_decimal_places(self):
        for text in ("0.001", "3.140", "1.000000000000000000000000000001"):
            with self.subTest(text=text), self.assertRaises(RuleError):
                inputs.cents(text)

    def test_not_finite(self):
        for text in ("NaN", "sNaN", "Infinity", "-Infinity"):
            with self.subTest(text=text), self.assertRaises(RuleError):
                inputs.cents(text)

    def test_exponent_does_not_crash(self):
        with self.assertRaises(RuleError):
            inputs.cents("1e999999")

    def test_largest_storable_price(self):
        self.assertEqual(inputs.cents("92233720368547758.07"), MAX_INTEGER)

    def test_one_cent_too_much(self):
        with self.assertRaises(RuleError):
            inputs.cents("92233720368547758.08")


class IntegerTest(unittest.TestCase):
    def test_sqlite_endpoints(self):
        for value in (-(2**63), 0, 1, MAX_INTEGER):
            self.assertEqual(inputs.number(str(value)), value)

    def test_not_an_integer(self):
        for text in ("", "1.5", "2人"):
            with self.subTest(text=text), self.assertRaises(RuleError):
                inputs.number(text)

    def test_outside_sqlite_range(self):
        for value in (-(2**63) - 1, MAX_INTEGER + 1):
            with self.subTest(value=value), self.assertRaises(RuleError):
                inputs.number(str(value))


class DateTest(unittest.TestCase):
    def test_missing_filter(self):
        self.assertIsNone(inputs.day_bound(""))
        self.assertIsNone(inputs.day_bound("", include_day=True))

    def test_leap_day_start(self):
        self.assertEqual(
            inputs.day_bound("2024-02-29"),
            int(datetime(2024, 2, 29).timestamp()),
        )

    def test_inclusive_end_uses_next_midnight(self):
        self.assertEqual(
            inputs.day_bound("2024-02-29", include_day=True),
            int(datetime(2024, 3, 1).timestamp()),
        )

    def test_year_boundary(self):
        self.assertEqual(
            inputs.day_bound("2026-12-31", include_day=True),
            int(datetime(2027, 1, 1).timestamp()),
        )

    def test_invalid_day(self):
        with self.assertRaises(RuleError):
            inputs.day_bound("2025-02-29")

    def test_end_has_no_successor(self):
        with self.assertRaises(RuleError):
            inputs.day_bound("9999-12-31", include_day=True)

    def test_local_clock(self):
        self.assertEqual(
            inputs.timestamp("2027-01-15 08:30"),
            int(datetime(2027, 1, 15, 8, 30).timestamp()),
        )

        for text in ("2027-01-15 23:59:59", "2027-01-15T23:59:59"):
            with self.subTest(text=text):
                self.assertEqual(
                    inputs.timestamp(text),
                    int(datetime(2027, 1, 15, 23, 59, 59).timestamp()),
                )

    def test_invalid_clock(self):
        for text in ("2027-01-15 24:00", "2027-01-15 24:00:00", "2027-01-15"):
            with self.subTest(text=text), self.assertRaises(RuleError):
                inputs.timestamp(text)

    def test_platform_rejects_calendar_conversion(self):
        # Windows 和 Linux 的可表示范围不同。只替代系统时间转换错误。
        with patch("ticketing.inputs.datetime") as dates:
            dates.strptime.return_value.timestamp.side_effect = OSError
            with self.assertRaises(RuleError):
                inputs.timestamp("0001-01-01 00:00")
            with self.assertRaises(RuleError):
                inputs.day_bound("0001-01-01")
