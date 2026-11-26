# 活动票务与报名系统

软件工程实验三。使用 Python 3.10 及以上版本，业务程序仅依赖标准库和随 Python 提供的 SQLite。以下命令均在本文件所在目录执行。

## 运行

```sh
python -m ticketing demo
python -m ticketing
```

第一条命令在独立内存库中演示双场次发布、报名、付款、退票、候补递补和验票。演示时钟会直接推进到开售、解冻和入场时刻，可在一次运行中看到全部结果。

第二条命令启动中文交互菜单。首次启动会在当前目录创建 `tickets.sqlite3`，并准备一个可立即报名的工作坊。下次启动会打开原数据库。也可以使用 `python -m ticketing --db 练习.sqlite3` 单独保存一份练习数据。

## 试一笔报名

1. 在公开入口选择“查看场次与票种”，输入活动编号 `1`。首次启动的示例中，票种 `1` 是上午免费体验票，票种 `2` 是下午 30 元普通票。
2. 选择“登录账号”，使用 `lin` 和本地演示口令 `ticket-demo`。在“报名”中输入活动 `1`、票种 `2`，请求编号可留空。记下返回的报名编号和付款截止时间。
3. 选择“模拟付款”，输入报名编号并确认。在“我的票夹”中可以看到入场凭证。退票后可在“报名详情与资金记录”查看原付款和等额退款。
4. 在公开入口登录 `xinghe_org`，选择“容量、签到与缺席统计”或“导出脱敏名单 CSV”，查看同一笔报名的结果。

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

安装了 GNU Make 时可执行 `make build`、`make test`、`make size` 和 `make demo`。要指定解释器，可运行 `make PYTHON=python3 build`。安装 Ruff 的开发环境还可用 `make lint` 检查导入、代码格式和常见错误。

## 源码入口

| 文件 | 职责 |
| --- | --- |
| [desk.py](ticketing/desk.py)、[schema.sql](ticketing/schema.sql) | 固定账号登录、事务入口、关系表与容量视图 |
| [catalog.py](ticketing/catalog.py)、[organizations.py](ticketing/organizations.py) | 活动配置、按版本发布、公开查询与组织认证 |
| [bookings.py](ticketing/bookings.py) | 报名、收退款、名额冻结、候补和到期结算 |
| [operations.py](ticketing/operations.py)、[reports.py](ticketing/reports.py) | 检票、取消、库存统计、CSV 和日志 |
| [__main__.py](ticketing/__main__.py)、[demo.py](ticketing/demo.py) | 实际启动入口与可重现的全流程演示 |
| [业务用例](tests/test_ticketing.py)、[菜单用例](tests/test_cli.py) | 规则边界、交互入口与重启后的结果 |
