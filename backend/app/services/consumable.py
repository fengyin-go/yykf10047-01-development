"""耗材领用领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ConsumableService(BaseModuleService):
    MODULE = "consumable"
    ENTITY = "耗材领用"
    OPERATION_TERM = "领用确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["耗材名称", "领用数量", "领用日期", "归还状态", "负责人", "附注"]
    REQUIRED_FIELDS = ["耗材名称", "领用数量", "领用日期"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"领用确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
