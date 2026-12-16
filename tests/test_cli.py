"""从真实命令行入口验证报名持久化和活动提交。"""

import csv
import io
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from ticketing.core import DEMO_PASSWORD

ROOT = Path(__file__).resolve().parents[1]


class CommandLineTest(unittest.TestCase):
    """每个场景使用独立的临时文件，通过标准输入操作菜单。"""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.database = self.directory / "tickets.sqlite3"

    def run_menu(self, choices):
        result = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "ticketing",
                "--db",
                str(self.database),
            ],
            cwd=ROOT,
            input="\n".join(choices) + "\n",
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
        self.assertNotIn("操作提示：", result.stdout)
        return result.stdout

    def test_purchase_reopen_wallet_and_export(self):
        first = self.run_menu(
            [
                "3",
                "lin",
                DEMO_PASSWORD,
                "3",
                "1",
                "2",
                "cli-001",
                "4",
                "1",
                "y",
                "0",
                "0",
            ]
        )
        self.assertIn("付款成功，入场凭证", first)
        self.assertIn("已创建本地演示账号", first)
        export_path = self.directory / "名单.csv"
        second = self.run_menu(
            [
                "3",
                "lin",
                DEMO_PASSWORD,
                "5",
                "0",
                "3",
                "xinghe_org",
                DEMO_PASSWORD,
                "11",
                "1",
                "",
                "",
                "已报名",
                str(export_path),
                "0",
                "0",
            ]
        )
        self.assertNotIn("已创建本地演示账号", second)
        self.assertIn("普通票  30.00 元  已报名", second)
        text = export_path.read_text(encoding="utf-8-sig")
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(len(rows[0]), 9)
        self.assertEqual(rows[1][3:7], ["lin", "", "", "已报名"])

    def test_organizer_editor_to_public_details(self):
        today = datetime.now().replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        choices = [
            "3",
            "xinghe_org",
            DEMO_PASSWORD,
            "2",
            "版画公开课",
            "图书馆",
            "体验版画",
            "场地许可",
            "n",
        ]
        for index, name in enumerate(("早场", "晚场")):
            start = today + timedelta(days=21, hours=4 * index)
            times = [
                today + timedelta(days=1),
                today + timedelta(days=20),
                start,
                start + timedelta(hours=2),
            ]
            choices.extend(["2", name])
            choices.extend(x.strftime("%Y-%m-%d %H:%M") for x in times)
            choices.extend(["10", "1", "y", "体验票", "0", "8"])
        choices.extend(
            [
                "0",
                "y",
                "y",
                "0",
                "3",
                "admin",
                DEMO_PASSWORD,
                "2",
                "2",
                "y",
                "0",
                "2",
                "2",
                "0",
            ]
        )
        text = self.run_menu(choices)
        self.assertIn("已提交审核", text)
        self.assertIn("活动 2 已发布", text)
        self.assertIn("版画公开课  |  图书馆", text)
        self.assertIn("早场", text)
        self.assertIn("晚场", text)

    def test_invalid_form_input_returns_to_the_menu(self):
        # 先让两次查询失败，再在编辑器里输入异常票价，最后正常查看活动。
        choices = [
            "1",
            "",
            "",
            "",
            "9999-12-31",
            "2",
            "11199999999999999999991",
            "3",
            "xinghe_org",
            DEMO_PASSWORD,
            "2",
            "美术课",
            "教室",
            "体验",
            "场地证明",
            "n",
            "2",
            "早场",
            "2027-01-01 08:00",
            "2027-01-03 08:00",
            "2027-01-03 09:00",
            "2027-01-03 12:00",
            "10",
            "1",
            "y",
            "体验票",
            "9e999999",
            "0",
            "n",
            "0",
            "2",
            "1",
            "0",
        ]
        result = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "ticketing",
                "--db",
                str(self.database),
            ],
            cwd=ROOT,
            input="\n".join(choices) + "\n",
            encoding="utf-8",
            capture_output=True,
            check=True,
        )
        self.assertEqual(result.stdout.count("操作提示："), 3)
        self.assertIn("日期", result.stdout)
        self.assertIn("整数范围", result.stdout)
        self.assertIn("非负金额", result.stdout)
        self.assertIn("下午共创场", result.stdout.rsplit("操作提示：", 1)[1])
        self.assertNotIn("Traceback", result.stderr)
