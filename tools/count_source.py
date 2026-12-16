"""统计应用源码，区分交互程序、样例演示和 SQL。"""

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "ticketing"


def counts(path):
    """返回物理行和扣除空行、整行注释、Python 文档字符串后的行数。"""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    docs = set()
    if path.suffix in (".py", ".pyw"):
        for node in ast.walk(ast.parse(source)):
            if not isinstance(
                node, (ast.Module, ast.ClassDef, ast.FunctionDef)
            ):
                continue
            if ast.get_docstring(node, clean=False) is not None:
                first = node.body[0]
                docs.update(range(first.lineno, first.end_lineno + 1))
    effective = sum(
        1
        for index, line in enumerate(lines, 1)
        if line.strip()
        and not line.lstrip().startswith(("#", "--"))
        and index not in docs
    )
    return len(lines), effective


def main():
    """只扫描发布的应用目录，测试、说明和构建脚本不计入。"""
    totals = {
        "交互程序 Python": [0, 0],
        "桌面图形界面 Python": [0, 0],
        "样例与演示 Python": [0, 0],
        "SQLite 建表与视图": [0, 0],
    }
    for path in [*PACKAGE.rglob("*"), PACKAGE.parent / "启动图形界面.pyw"]:
        if path.suffix == ".sql":
            group = "SQLite 建表与视图"
        elif path.name in ("demo.py", "example.py"):
            group = "样例与演示 Python"
        elif (
            path.suffix == ".pyw"
            or path.parent.name == "gui"
            and path.suffix == ".py"
        ):
            group = "桌面图形界面 Python"
        elif path.suffix == ".py":
            group = "交互程序 Python"
        else:
            continue
        physical, effective = counts(path)
        totals[group][0] += physical
        totals[group][1] += effective
    for name, (physical, effective) in totals.items():
        print(f"{name}: 物理行 {physical}，有效行 {effective}")
    print(
        f"合计: 物理行 {sum(row[0] for row in totals.values())}，"
        f"有效行 {sum(row[1] for row in totals.values())}"
    )


if __name__ == "__main__":
    main()
