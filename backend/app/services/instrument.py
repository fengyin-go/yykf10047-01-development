"""仪器校准领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class InstrumentService(BaseModuleService):
    MODULE = "instrument"
    ENTITY = "仪器校准"
    OPERATION_TERM = "校准确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["仪器名称", "校准日期", "校准结果", "下次校准", "负责人", "附注"]
    REQUIRED_FIELDS = ["仪器名称", "校准日期", "校准结果"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"校准确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
