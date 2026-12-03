"""C-41 结论审阅联的标准场景数据。

同一次送审的「结论摘要 + 方案版本 + 数据附件」构成不可变快照；
旧稿 A（V2 + 附件 A，其中一件在途）与更正版 B（V3 + 附件 B）
共用结论编号 C-41，但各自是独立的审阅联与领件记录。

本模块不依赖 app.store，便于 seed 与领域服务共用同一份口径。
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from typing import Any

CONCLUSION_NO = "C-41"
CONCLUSION_ID = 4
OWNER = "沈知行"
REVIEWER = "林岚"

# ---- 原案卷（conclusion 模块中的 C-41 记录）-----------------------------
# 原案卷是负责人持续维护的活档案：补交附件发生在这里；
# 审阅联里的快照不会随后续修改而变化。
CASE_FILE: dict[str, Any] = {
    "id": CONCLUSION_ID,
    "status": "待确认",
    "pending": True,
    "abnormal": False,
    "结论编号": CONCLUSION_NO,
    "案卷编号": "J-C41",
    "关联方案": "FA-C41（C-41 药效学验证方案）",
    # 原案卷当前内容已随更正版 B 更新；旧稿 A 的原摘要只保存在审阅联快照里。
    "结论摘要": (
        "更正版 B 摘要：按 V3 方案完成复测后，C-41 关键指标组间偏差收敛至 3% 以内，"
        "首轮偏差系平行样操作差异所致，原结论 C-41 成立并附更正说明。"
    ),
    "数据附件": "附件B（B-1 复测数据集、B-2 统计报告、B-3 更正说明）；附件A 历史件见附件清单",
    "负责人": OWNER,
    "附注": (
        "同一结论编号 C-41：旧稿 A 对应 V2 方案与附件 A（A-2 平行样复核记录曾在途）；"
        "更正版 B 对应 V3 方案与附件 B。评审退回只针对被退回的稿次。"
    ),
    "附件清单": [
        {
            "code": "A-1",
            "name": "附件A-1：C-41 首轮观测数据.csv",
            "kind": "数据附件",
            "draft": "A",
            "available": True,
            "state": "已到件",
            "note": "",
        },
        {
            "code": "A-2",
            "name": "附件A-2：平行样复核记录.pdf",
            "kind": "数据附件",
            "draft": "A",
            "available": False,
            "state": "在途",
            "note": "快递在途，送审时该件尚未到件，评审端须明示缺这一件",
        },
        {
            "code": "B-1",
            "name": "附件B-1：C-41 更正版复测原始数据集.csv",
            "kind": "数据附件",
            "draft": "B",
            "available": True,
            "state": "已到件",
            "note": "",
        },
        {
            "code": "B-2",
            "name": "附件B-2：复测统计分析报告.pdf",
            "kind": "数据附件",
            "draft": "B",
            "available": True,
            "state": "已到件",
            "note": "",
        },
        {
            "code": "B-3",
            "name": "附件B-3：更正说明（摘要与方案版本变更）.pdf",
            "kind": "说明文件",
            "draft": "B",
            "available": True,
            "state": "已到件",
            "note": "",
        },
    ],
    "附件补交记录": [],
}

# ---- 方案版本（protocol 模块）-------------------------------------------
PROTOCOL_V2: dict[str, Any] = {
    "id": 4,
    "status": "已确认",
    "pending": False,
    "abnormal": False,
    "方案编号": "FA-C41",
    "方案版本": "V2",
    "适用范围": "C-41 结论首轮验证（旧稿 A 送审锁定版本）",
    "批准日期": "2026-11-20",
    "负责人": OWNER,
    "附注": "C-41 旧稿 A 审阅联快照中的方案版本，事后不随 V3 更新",
}

PROTOCOL_V3: dict[str, Any] = {
    "id": 5,
    "status": "已确认",
    "pending": False,
    "abnormal": False,
    "方案编号": "FA-C41",
    "方案版本": "V3",
    "适用范围": "C-41 更正版 B 复测（更正稿送审版本）",
    "批准日期": "2026-12-01",
    "负责人": OWNER,
    "附注": "C-41 更正版 B 审阅联快照中的方案版本",
}

# ---- 旧稿 A 送审快照（首次提交的标准内容，重试必须幂等回到这一联）--------
SUBMIT_A: dict[str, Any] = {
    "conclusion_no": CONCLUSION_NO,
    "conclusion_id": CONCLUSION_ID,
    "revision": "A",
    "idempotency_key": "c41-submit-a-first",
    "submitted_by": OWNER,
    "remark": "首次送审：V2 方案 + 附件 A；附件 A-2 平行样复核记录尚有一份在途。",
    "summary": (
        "原稿摘要 A：C-41 首轮实验依据 FA-C41 V2 方案完成，三组重复观测均值 42.7、"
        "组间偏差 6.8%，初步支持结论 C-41 成立；附件 A 为本轮观测与复核材料。"
    ),
    "protocol": {
        "no": "FA-C41",
        "version": "V2",
        "title": "C-41 药效学验证方案（V2）",
        "approved_at": "2026-11-20",
    },
    "attachments": [
        {
            "code": "A-1",
            "name": "附件A-1：C-41 首轮观测数据.csv",
            "kind": "数据附件",
            "available": True,
            "state": "已到件",
            "note": "评审员已读到的主数据",
        },
        {
            "code": "A-2",
            "name": "附件A-2：平行样复核记录.pdf",
            "kind": "数据附件",
            "available": False,
            "state": "在途",
            "note": "尚有一份在途，评审时找不到该件须指出缺 A-2",
        },
    ],
}

# ---- 更正版 B 送审快照（同一结论编号的新稿，独立审阅联与领件记录）--------
SUBMIT_B: dict[str, Any] = {
    "conclusion_no": CONCLUSION_NO,
    "conclusion_id": CONCLUSION_ID,
    "revision": "B",
    "idempotency_key": "c41-submit-b-corrected",
    "submitted_by": OWNER,
    "remark": "更正版 B：改用 V3 方案并附附件 B，摘要同步更正。",
    "summary": (
        "更正版摘要 B：依据 FA-C41 V3 方案复测，C-41 关键指标偏差收敛至 3% 以内，"
        "首轮 6.8% 的偏差定位为平行样操作差异，结论 C-41 维持成立，摘要已更正。"
    ),
    "protocol": {
        "no": "FA-C41",
        "version": "V3",
        "title": "C-41 药效学验证方案（V3 更正版）",
        "approved_at": "2026-12-01",
    },
    "attachments": [
        {
            "code": "B-1",
            "name": "附件B-1：C-41 更正版复测原始数据集.csv",
            "kind": "数据附件",
            "available": True,
            "state": "已到件",
            "note": "",
        },
        {
            "code": "B-2",
            "name": "附件B-2：复测统计分析报告.pdf",
            "kind": "数据附件",
            "available": True,
            "state": "已到件",
            "note": "",
        },
        {
            "code": "B-3",
            "name": "附件B-3：更正说明（摘要与方案版本变更）.pdf",
            "kind": "说明文件",
            "available": True,
            "state": "已到件",
            "note": "",
        },
    ],
}

SEED_RECEIPT_TOKEN = "c41a-linlan-receipt-9f3a2c7e"
SEED_RECEIPT_NO = "LJ-C41-A-001"


def snapshot_fingerprint(snapshot: dict[str, Any]) -> str:
    """对同次送审快照内容取指纹：摘要/方案版本/附件任一变化即视为新稿。"""
    basis = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]


def build_snapshot(payload: dict[str, Any]) -> dict[str, Any]:
    """把送审报文规范化为冻结快照（只保留同次送审应锁定的字段）。"""
    protocol_in = payload.get("protocol") or {}
    if not isinstance(protocol_in, dict):
        protocol_in = {"version": str(protocol_in)}
    protocol = {
        "no": str(protocol_in.get("no") or payload.get("protocol_no") or "").strip(),
        "version": str(
            protocol_in.get("version") or payload.get("protocol_version") or ""
        ).strip(),
        "title": str(protocol_in.get("title") or payload.get("protocol_title") or "").strip(),
        "approved_at": str(protocol_in.get("approved_at") or "").strip(),
    }
    attachments: list[dict[str, Any]] = []
    for index, raw in enumerate(payload.get("attachments") or [], start=1):
        if isinstance(raw, str):
            item: dict[str, Any] = {"name": raw.strip()}
        elif isinstance(raw, dict):
            item = dict(raw)
        else:
            continue
        name = str(item.get("name") or item.get("文件名") or "").strip()
        if not name:
            continue
        code = str(item.get("code") or item.get("编号") or f"ATT-{index}").strip()
        available = item.get("available", item.get("可读取", True))
        if isinstance(available, str):
            available = available.strip() not in {"false", "0", "否", "缺失", "在途", "未到件"}
        state = str(item.get("state") or item.get("状态") or ("已到件" if available else "缺失")).strip()
        attachments.append(
            {
                "code": code,
                "name": name,
                "kind": str(item.get("kind") or item.get("类型") or "数据附件").strip(),
                "available": bool(available),
                "state": state,
                "note": str(item.get("note") or item.get("说明") or "").strip(),
            }
        )
    snapshot = {
        "conclusion_no": str(payload.get("conclusion_no") or "").strip(),
        "summary": str(payload.get("summary") or payload.get("结论摘要") or "").strip(),
        "protocol": protocol,
        "attachments": attachments,
    }
    return snapshot


def missing_attachments(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    """列出快照中找不到/未到件的材料，逐项给出编号与名称（缺哪一件一目了然）。"""
    missing: list[dict[str, Any]] = []
    for item in snapshot.get("attachments", []):
        if not item.get("available", True) or item.get("state") in {"在途", "缺失", "未到件", "无法读取"}:
            missing.append(
                {
                    "code": item.get("code", ""),
                    "name": item.get("name", ""),
                    "state": item.get("state", "缺失"),
                    "reason": item.get("note") or f"材料状态为「{item.get('state', '缺失')}」，评审端无法读取",
                }
            )
    return missing


def build_seed_docket_a() -> dict[str, Any]:
    """构造开场即存在的 C-41 旧稿 A 审阅联（已发出 + 林岚已领件并读到一半）。"""
    snapshot = build_snapshot(SUBMIT_A)
    fp = snapshot_fingerprint(snapshot)
    docket = {
        "id": 1,
        "docket_no": "YL-C41-A",
        "conclusion_no": CONCLUSION_NO,
        "conclusion_id": CONCLUSION_ID,
        "revision": "A",
        "revision_label": "旧稿 A（首轮送审）",
        "draft_fingerprint": fp,
        "idempotency_key": SUBMIT_A["idempotency_key"],
        "status": "评审中",
        "submitted_by": OWNER,
        "submitted_at": "2026-12-02 09:15:00",
        "remark": SUBMIT_A["remark"],
        "snapshot": snapshot,
        "claims": [
            {
                "id": 1,
                "receipt_no": SEED_RECEIPT_NO,
                "token": SEED_RECEIPT_TOKEN,
                "reviewer": REVIEWER,
                "reviewer_role": "同行评审员",
                "claimed_at": "2026-12-02 14:05:00",
                "status": "评审中",
                "read_codes": ["A-1"],
                "read_log": [
                    {
                        "code": "A-1",
                        "name": "附件A-1：C-41 首轮观测数据.csv",
                        "at": "2026-12-02 14:20:00",
                    }
                ],
                "opinion": "",
                "result": None,
                "return_items": [],
                "reviewed_at": None,
            }
        ],
        "events": [
            {
                "id": 1,
                "at": "2026-12-02 09:15:00",
                "type": "送审",
                "actor": OWNER,
                "detail": {"message": "C-41 旧稿 A 审阅联已发出：同联锁定 V2 方案、原摘要 A 与附件 A"},
            },
            {
                "id": 2,
                "at": "2026-12-02 14:05:00",
                "type": "领取",
                "actor": REVIEWER,
                "detail": {"receipt_no": SEED_RECEIPT_NO, "message": "同行评审凭领件视图签收旧稿 A"},
            },
            {
                "id": 3,
                "at": "2026-12-02 14:20:00",
                "type": "阅读进度",
                "actor": REVIEWER,
                "detail": {
                    "read_codes": ["A-1"],
                    "message": "已读到附件 A-1；附件 A-2 仍在途，断线后凭回执恢复原稿继续审",
                },
            },
        ],
        "latest_verdict": None,
    }
    return docket


def seed_review_rows() -> dict[str, list[dict[str, Any]]]:
    """SEED_ROWS 中新增的 cr_docket 模块初始数据。"""
    return {"cr_docket": [build_seed_docket_a()]}


def canonical_submit_payload(revision: str) -> dict[str, Any]:
    """返回标准 A/B 送审报文的深拷贝，供演示重置与测试复用。"""
    return deepcopy(SUBMIT_A if revision.upper() == "A" else SUBMIT_B)
