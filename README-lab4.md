# 活动票务与报名系统

软件工程实验四，基于实验三的“聚场”桌面程序。使用 Python 3.10 及以上版本。桌面窗口使用 Tkinter，数据保存在本地 SQLite 文件中。以下命令均在本文件所在目录执行。

## 实验四的验证方法

先执行 `python -m unittest discover -s tests -v`。测试只创建内存库或临时数据库，不会使用实际报名数据。Linux 没有桌面时可用 `xvfb-run -a` 启动这一命令。CI 以 Python 3.12 运行同一套用例。

- [输入转换](tests/test_inputs.py) 检查金额、整数、日期区间和场次时间。表单票价使用普通十进制元，最多两位小数，入库时按整数分保存。金额不能使用科学计数法。场次时间按本地 YYYY-MM-DD HH:MM 输入，可以保留秒数。小时范围为 00 至 23，次日零时请填写次日的 00:00。
- [活动边界](tests/test_catalog_bounds.py) 检查容量、限购、整数分、页码和修订失败后的库存。
- [跨模块流程](tests/test_flow.py) 使用真实 SQLite 文件，走完认证、送审、报名、付款、退票、重启、递补、核销和导出。
- [菜单](tests/test_cli.py) 与 [窗口](tests/test_gui.py) 验证输入错误后仍能继续操作。

只统计表单转换模块的覆盖率时执行以下命令。

```sh
python -m pip install coverage==7.18.0
python -m coverage run --branch --source=ticketing.inputs -m unittest discover -s tests -p test_inputs.py
python -m coverage report -m --fail-under=80
```

## 运行

在安装了 Python 和 Tk 的 Windows 电脑上，双击本目录的 [启动图形界面.pyw](启动图形界面.pyw) 即可打开“聚场”。也可以从终端启动。

```sh
python -m ticketing gui
```

首次打开会创建 `tickets.sqlite3`，其中有七个演示账号和一个可立即报名的双场次工作坊。左下角可以登录或退出。窗口与原命令行共用这份数据。启动命令加上 `--db 练习.sqlite3` 可使用独立的练习库。

运行 `python -m ticketing` 打开原中文交互菜单。运行 `python -m ticketing demo` 会在独立内存库中自动演示发布、付款、退票、递补和验票，演示时钟会推进到对应时刻。

## 在窗口中试一笔报名

1. 点击“登录演示账号”，选择参与者 `lin`，输入口令 `ticket-demo`。
2. 在“发现活动”选中春日创作工作坊，再选“下午共创场 / 普通票”。点击“报名”并确认，请求编号可留空。
3. 窗口转到“我的票夹”。点击“模拟付款”确认支付 30.00 元，票夹随即显示可复制的入场凭证。点击“取消报名 / 退票”可查看付款和退款两笔记录。
4. 退出后用组织者 `xinghe_org` 登录，在“活动管理”选中工作坊，点击“库存与名单”，可核对剩余、预占、占用与冻结，并按活动、场次或票种导出 CSV。

交互模式使用本机时间，真实到达场次开始时才能核销。自动演示内的日期仅用于复现实验。

| 演示账号 | 固定身份 | 可尝试的操作 |
| --- | --- | --- |
| `lin`、`chen`、`zhou` | 参与者 | 报名、付款、退票、候补、票夹和消息 |
| `xinghe_org` | 已认证组织者 | 创建多场次草稿、修订送审、检票授权、名单与统计 |
| `qinglan_org` | 待认证组织者 | 提交认证、查看驳回原因、补交材料 |
| `staff01` | 检票人员 | 在已获授权的场次输入凭证并核销 |
| `admin` | 平台管理员 | 审核组织与活动、管理取消、查看统计和日志 |

以上账号仅供本地课堂演示，使用同一个演示口令。实名票可使用十八位虚构号码，例如 `000000000000001234`。

## 构建与验证

```sh
python -m compileall -q -f ticketing
python -m unittest discover -s tests -v
python tools/count_source.py
```

安装了 GNU Make 时可执行 `make gui`、`make build`、`make test`、`make size` 和 `make demo`。要指定解释器，可运行 `make PYTHON=python3 build`。安装 Ruff 的开发环境还可用 `make lint` 检查导入、代码格式和常见错误。窗口用例会实际打开 Tk 窗口，需在有图形桌面的环境中执行。

## 源码入口

| 文件 | 职责 |
| --- | --- |
| [desk.py](ticketing/desk.py)、[schema.sql](ticketing/schema.sql) | 固定账号登录、事务入口、关系表与容量视图 |
| [catalog.py](ticketing/catalog.py)、[organizations.py](ticketing/organizations.py) | 活动配置、按版本发布、公开查询与组织认证 |
| [bookings.py](ticketing/bookings.py) | 报名、收退款、名额冻结、候补和到期结算 |
| [operations.py](ticketing/operations.py)、[reports.py](ticketing/reports.py) | 检票、取消、库存统计、CSV 和日志 |
| [__main__.py](ticketing/__main__.py)、[demo.py](ticketing/demo.py) | 实际启动入口与可重现的全流程演示 |
| [桌面窗口](ticketing/gui/app.py)、[活动编辑器](ticketing/gui/editor.py) | 角色导航、表单、场次与票种选择 |
| [业务用例](tests/test_ticketing.py)、[菜单用例](tests/test_cli.py)、[桌面用例](tests/test_gui.py) | 规则边界、数据持久化及窗口跨角色操作 |
