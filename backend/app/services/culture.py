"""培养监测领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class CultureService(BaseModuleService):
    def after_create(self, entry):
        if "异常" in entry.get("生长状态", ""):
            from app.store import store
            sr = store.rows("safety")
            sid = max((int(r.get("id", 0)) for r in sr), default=0) + 1
            sr.append({"id": sid, "巡检日期": entry.get("接种日期", ""),
                "巡检区域": "培养室", "隐患描述": f"培养基{entry.get('培养基批号','')}出现异常生长",
                "整改期限": entry.get("收获时间", ""), "负责人": entry.get("负责人", ""),
                "附注": "自动生成", "status": "草稿", "pending": True, "abnormal": False})
    MODULE = "culture"
    ENTITY = "培养监测"
    OPERATION_TERM = "监测确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["培养基批号", "接种日期", "生长状态", "收获时间", "负责人", "附注"]
    REQUIRED_FIELDS = ["培养基批号", "接种日期", "生长状态"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"监测确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
