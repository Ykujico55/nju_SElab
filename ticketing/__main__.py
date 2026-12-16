"""启动交互菜单或独立的课程演示。"""

import argparse
import getpass
import importlib
import sys

from ticketing import catalog, demo, example, participant, workspace
from ticketing.console import ask, browse, menu, print_results, public_detail
from ticketing.core import ACCOUNTS, DEMO_PASSWORD, PARTICIPANT
from ticketing.desk import Desk


def accounts():
    """列出用于本地实验的账号，身份在初始化时确定。"""
    for username, label, role in ACCOUNTS:
        print(f"  {username:12} {label}（{role}）")
    print(f"本地演示账号的口令均为 {DEMO_PASSWORD}")


def login(desk):
    """选择演示账号并校验口令，然后进入相应工作区。"""
    accounts()
    username = ask("账号")
    if sys.stdin.isatty():
        password = getpass.getpass("口令 > ")
    else:
        password = input("口令 > ")
    actor = desk.login(username, password)
    try:
        if actor.role == PARTICIPANT:
            participant.workspace(desk)
        else:
            workspace.workspace(desk)
    finally:
        desk.logout()


def interactive(path, *, graphical=False):
    """首次启动准备样例，后续启动打开同一个 SQLite 文件。"""
    desk = Desk(path)
    try:
        if desk.is_new:
            example.seed(desk)
        if graphical:
            importlib.import_module("ticketing.gui.app").run(desk)
            return
        if desk.is_new:
            print("已创建本地演示账号和春日创作工作坊。")
        print("\n活动票务与报名系统")
        print_results(desk.run(catalog.search))
        menu(
            "公开入口",
            [
                ("筛选公开活动", lambda: browse(desk)),
                ("查看场次与票种", lambda: public_detail(desk)),
                ("登录账号", lambda: login(desk)),
                ("查看演示账号", accounts),
            ],
            back="退出程序",
        )
    finally:
        desk.close()


def main():
    """解析数据库文件与运行模式。"""
    parser = argparse.ArgumentParser(description="活动票务与报名系统")
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("menu", "gui", "demo"),
        default="menu",
        help="命令行菜单、桌面窗口或自动演示",
    )
    parser.add_argument(
        "--db",
        default="tickets.sqlite3",
        help="交互模式的 SQLite 文件，默认 tickets.sqlite3",
    )
    args = parser.parse_args()
    if args.mode == "demo":
        demo.run()
    else:
        try:
            interactive(args.db, graphical=args.mode == "gui")
        except (EOFError, KeyboardInterrupt):
            print("\n已退出程序。")


if __name__ == "__main__":
    main()
