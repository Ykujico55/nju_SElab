"""在 Windows 中双击打开聚场，数据库保存在本文件旁边。"""

from pathlib import Path

from ticketing.__main__ import interactive

if __name__ == "__main__":
    interactive(Path(__file__).with_name("tickets.sqlite3"), graphical=True)
