"""实验方案领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ProtocolService(BaseModuleService):
    MODULE = "protocol"
    ENTITY = "实验方案"
    OPERATION_TERM = "批准方案"
    ACTION_HOLD = None
    LIST_FIELDS = ["方案编号", "方案版本", "适用范围", "批准日期", "负责人", "附注"]
    REQUIRED_FIELDS = ["方案编号", "方案版本", "适用范围"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"批准方案": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
