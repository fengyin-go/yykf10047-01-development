"""灭菌记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SterilizationService(BaseModuleService):
    MODULE = "sterilization"
    ENTITY = "灭菌记录"
    OPERATION_TERM = "灭菌确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["灭菌方法", "灭菌温度", "持续时间", "处理物品", "负责人", "附注"]
    REQUIRED_FIELDS = ["灭菌方法", "灭菌温度", "持续时间"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"灭菌确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
