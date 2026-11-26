"""首次启动的样例活动与可重现的演示数据。"""

from ticketing import catalog, operations, organizations
from ticketing.core import DEMO_PASSWORD


def workshop(sale_at):
    """构造双场次活动，少量票额便于观察售罄与递补。"""
    day = catalog.DAY
    morning_start = sale_at + 25 * day
    afternoon_start = morning_start + 4 * 3600
    closes = morning_start - 16 * 3600
    morning = catalog.SessionPlan(
        "上午体验场",
        sale_at,
        closes,
        morning_start,
        morning_start + 7200,
        capacity=4,
        tickets=[catalog.TicketPlan("免费体验票", 0, 2)],
    )
    afternoon = catalog.SessionPlan(
        "下午共创场",
        sale_at + 7 * day,
        closes,
        afternoon_start,
        afternoon_start + 3 * 3600,
        capacity=3,
        tickets=[
            catalog.TicketPlan("普通票", 3000, 1),
            catalog.TicketPlan("材料票", 5000, 1),
        ],
    )
    return catalog.EventPlan(
        "春日创作工作坊",
        "大学生活动中心",
        "上午体验版画，下午分组完成一件纸艺作品。",
        "上午和下午的场地使用证明",
        sessions=[morning, afternoon],
    )


def certify_organizer(desk):
    """通过与人工操作相同的入口完成星河创客社的认证。"""
    desk.login("xinghe_org", DEMO_PASSWORD)
    application_id = desk.run(organizations.apply, "星河创客社登记证明")
    desk.login("admin", DEMO_PASSWORD)
    desk.run(organizations.review, application_id, True)


def publish_example(desk, plan):
    """组织者提交活动，管理员审核发布，组织者授予检票权限。"""
    desk.login("xinghe_org", DEMO_PASSWORD)
    event_id = desk.run(catalog.save, plan)
    version_id = desk.run(catalog.submit, event_id)
    desk.login("admin", DEMO_PASSWORD)
    desk.run(catalog.review, event_id, version_id, True)
    desk.login("xinghe_org", DEMO_PASSWORD)
    desk.run(operations.grant, event_id, "staff01")
    desk.logout()
    return event_id


def seed(desk):
    """首次运行生成两个正在报名的场次，之后保留用户自己的数据。"""
    certify_organizer(desk)
    sale_at = desk.now - 8 * catalog.DAY
    return publish_example(desk, workshop(sale_at))
