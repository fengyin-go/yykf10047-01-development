"""废液处理领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class WasteService(BaseModuleService):
    def after_create(self, entry):
        from datetime import date, datetime
        from app.store import store
        try:
            d = datetime.strptime(entry.get("产生日期", ""), "%Y-%m-%d").date()
            if (date.today() - d).days > 30:
                entry["abnormal"] = True
                dr = store.rows("deviation")
                did = max((int(r.get("id", 0)) for r in dr), default=0) + 1
                dr.append({"id": did, "偏差描述": f"废液{entry.get('废液类型','')}超30天未处理",
                    "发现时间": str(date.today()), "影响评估": "环境污染风险",
                    "纠正措施": "立即安排处理", "负责人": entry.get("负责人", ""),
                    "附注": "", "status": "草稿", "pending": True, "abnormal": False})
        except:
            pass
    MODULE = "waste"
    ENTITY = "废液处理"
    OPERATION_TERM = "处理确认"
    ACTION_HOLD = None
    LIST_FIELDS = ["废液类型", "产生日期", "处理方式", "处理结果", "负责人", "附注"]
    REQUIRED_FIELDS = ["废液类型", "产生日期", "处理方式"]
    STATUS_ORDER = ["草稿", "待确认", "已确认", "已撤回"]
    ACTION_RULES = {"处理确认": "已确认", "提交确认": "待确认", "撤回记录": "已撤回"}
    NEGATIVE_ACTIONS = ["撤回记录"]
