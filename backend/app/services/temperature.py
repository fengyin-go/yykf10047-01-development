"""温控日志领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class TemperatureService(BaseModuleService):
    MODULE = "temperature"
    ENTITY = "温控日志"
    OPERATION_TERM = "温控确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["记录时间", "设定温度", "实际温度", "调节状态", "负责人", "附注"]
    REQUIRED_FIELDS = ["记录时间", "设定温度", "实际温度"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"温控确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
