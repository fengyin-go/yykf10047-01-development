"""标本制作领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class SpecimenService(BaseModuleService):
    MODULE = "specimen"
    ENTITY = "标本制作"
    OPERATION_TERM = "标本确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["标本编号", "来源样本", "制作方法", "保存位置", "负责人", "附注"]
    REQUIRED_FIELDS = ["标本编号", "来源样本", "制作方法"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"标本确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
