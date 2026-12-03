"""结论审阅联领域服务。

一条审阅联（docket）是一次送审的不可变档案：同联的结论摘要、方案版本、
数据附件在送审时快照锁定；同一结论编号 C-41 的不同稿次（A 旧稿 / B 更正版）
是不同的联，各自拥有独立的领件记录（claim 回执）。

幂等口径：
- 同一送审报文（或同一 idempotency_key / 快照指纹）重复提交，只保留一张联；
- 新稿快照指纹不同，一定生成新联与新的领件记录。

评审结论（通过 / 退回补件）写回联聚合，结论页通过 board 聚合读到
「针对具体稿次」的退回，从而同步到结论待审清单。
"""
from __future__ import annotations

import re
import secrets
from copy import deepcopy
from typing import Any

from app.review_scenario import (
    CONCLUSION_NO,
    build_seed_docket_a,
    build_snapshot,
    missing_attachments,
    snapshot_fingerprint,
)
from app.store import store

DOCKET_MODULE = "cr_docket"

RESULT_ALIASES = {
    "通过": "通过",
    "同意": "通过",
    "同意通过": "通过",
    "评审通过": "通过",
    "签收通过": "通过",
    "予以通过": "通过",
    "退回补件": "退回补件",
    "退回": "退回补件",
    "退回补材料": "退回补件",
    "补件": "退回补件",
    "退回修改": "退回补件",
}

DOCKET_STATUS_PENDING = "待领取"
DOCKET_STATUS_REVIEWING = "评审中"
DOCKET_STATUS_APPROVED = "已通过"
DOCKET_STATUS_RETURNED = "退回补件"


def now_text() -> str:
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def code_slug(conclusion_no: str) -> str:
    """把结论编号压成联号/回执号可用的片段：C-41 -> C41（保留中文与字母数字）。"""
    return re.sub(r"[^0-9A-Za-z一-鿿]+", "", str(conclusion_no or "")).upper() or "CONC"  # noqa: RUF001

def _next_id(rows: list[dict[str, Any]]) -> int:
    return max((int(row.get("id", 0)) for row in rows), default=0) + 1


def _append_event(docket: dict[str, Any], event_type: str, actor: str, detail: dict[str, Any]) -> dict[str, Any]:
    events = docket.setdefault("events", [])
    event = {
        "id": max((int(e.get("id", 0)) for e in events), default=0) + 1,
        "at": now_text(),
        "type": event_type,
        "actor": actor or "系统",
        "detail": detail,
    }
    events.append(event)
    return event


def _draft_view(docket: dict[str, Any], *, with_claims: bool = True) -> dict[str, Any]:
    """对外的联视图：附带派生的缺件清单，快照原样返回（绝不关联实时案卷内容）。"""
    view = deepcopy(docket)
    view["missing_attachments"] = missing_attachments(docket.get("snapshot", {}))
    if not with_claims:
        view["claims"] = [
            {
                "id": c.get("id"),
                "receipt_no": c.get("receipt_no"),
                "token": c.get("token"),
                "reviewer": c.get("reviewer"),
                "status": c.get("status"),
                "claimed_at": c.get("claimed_at"),
                "result": c.get("result"),
                "read_codes": c.get("read_codes", []),
            }
            for c in docket.get("claims", [])
        ]
    return view


class ConclusionReviewDocketService:
    """结论审阅联：送审、领件回执、断线恢复、评审结论与结论待审清单同步。"""

    # ---------- 读模型 ----------

    def list_dockets(
        self,
        *,
        conclusion_no: str | None = None,
        status: str | None = None,
        keyword: str | None = None,
        page: int = 1,
        size: int = 50,
    ) -> tuple[list[dict[str, Any]], int]:
        rows = list(store.rows(DOCKET_MODULE))
        if conclusion_no:
            needle = conclusion_no.strip().casefold()
            rows = [r for r in rows if str(r.get("conclusion_no", "")).casefold() == needle]
        if status:
            rows = [r for r in rows if r.get("status") == status]
        if keyword:
            kw = keyword.strip().casefold()
            rows = [
                r
                for r in rows
                if kw in str(r.get("docket_no", "")).casefold()
                or kw in str(r.get("conclusion_no", "")).casefold()
                or kw in str(r.get("revision_label", "")).casefold()
                or kw in str(r.get("snapshot", {}).get("summary", "")).casefold()
            ]
        rows.sort(key=lambda r: int(r.get("id", 0)))
        total = len(rows)
        start = (page - 1) * size
        page_rows = rows[start : start + size]
        return [_draft_view(r, with_claims=False) for r in page_rows], total

    def get_docket(self, docket_id: int) -> dict[str, Any] | None:
        docket = store.find(DOCKET_MODULE, docket_id)
        return _draft_view(docket) if docket else None

    def get_docket_by_no(self, docket_no: str) -> dict[str, Any] | None:
        docket = next(
            (r for r in store.rows(DOCKET_MODULE) if r.get("docket_no") == docket_no),
            None,
        )
        return _draft_view(docket) if docket else None

    def list_claims(
        self,
        *,
        reviewer: str | None = None,
        docket_id: int | None = None,
        conclusion_no: str | None = None,
    ) -> list[dict[str, Any]]:
        claims: list[dict[str, Any]] = []
        for docket in store.rows(DOCKET_MODULE):
            for claim in docket.get("claims", []):
                item = deepcopy(claim)
                item["docket_id"] = docket["id"]
                item["docket_no"] = docket.get("docket_no")
                item["conclusion_no"] = docket.get("conclusion_no")
                item["revision"] = docket.get("revision")
                if reviewer and reviewer.strip().casefold() not in str(claim.get("reviewer", "")).casefold():
                    continue
                if docket_id is not None and docket["id"] != docket_id:
                    continue
                if conclusion_no and str(docket.get("conclusion_no", "")).casefold() != conclusion_no.strip().casefold():
                    continue
                claims.append(item)
        claims.sort(key=lambda c: (str(c.get("claimed_at", "")), int(c.get("id", 0))))
        return claims

    def claim_by_token(self, token: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """凭领件回执令牌恢复原稿审阅：返回 (claim, docket 视图)。"""
        token = (token or "").strip()
        if not token:
            return None, None
        for docket in store.rows(DOCKET_MODULE):
            for claim in docket.get("claims", []):
                if claim.get("token") == token:
                    return deepcopy(claim), _draft_view(docket)
        return None, None

    def board(self) -> dict[str, Any]:
        """结论待审清单读模型：原案卷 + 每个稿次的联、回执与最新退回。"""
        dockets = list(store.rows(DOCKET_MODULE))
        case_rows = list(store.rows("conclusion"))

        by_conclusion: dict[str, list[dict[str, Any]]] = {}
        for docket in dockets:
            by_conclusion.setdefault(str(docket.get("conclusion_no", "")), []).append(docket)

        conclusions: list[dict[str, Any]] = []
        seen: set[str] = set()
        case_by_no = {str(row.get("结论编号", "")): row for row in case_rows if row.get("结论编号")}
        for conclusion_no, drafts in by_conclusion.items():
            seen.add(conclusion_no)
            conclusions.append(self._conclusion_board_entry(conclusion_no, case_by_no.get(conclusion_no), drafts))
        # 已登记的 C-41 原案卷即使联数据被重置也仍出现在待审清单里。
        for conclusion_no, case in case_by_no.items():
            if conclusion_no in seen:
                continue
            if conclusion_no == CONCLUSION_NO or case.get("pending"):
                conclusions.append(self._conclusion_board_entry(conclusion_no, case, []))
        conclusions.sort(key=lambda c: c.get("conclusion_no", ""))

        all_claims = self.list_claims()
        missing_count = sum(len(missing_attachments(d.get("snapshot", {}))) for d in dockets)
        summary = {
            "dockets": len(dockets),
            "pending_claim": sum(1 for d in dockets if d.get("status") == DOCKET_STATUS_PENDING),
            "in_review": sum(1 for d in dockets if d.get("status") == DOCKET_STATUS_REVIEWING),
            "returned": sum(1 for d in dockets if d.get("status") == DOCKET_STATUS_RETURNED),
            "approved": sum(1 for d in dockets if d.get("status") == DOCKET_STATUS_APPROVED),
            "claims": len(all_claims),
            "missing_materials": missing_count,
        }
        events: list[dict[str, Any]] = []
        for docket in dockets:
            for event in docket.get("events", []):
                events.append(
                    {
                        **deepcopy(event),
                        "docket_id": docket["id"],
                        "docket_no": docket.get("docket_no"),
                        "conclusion_no": docket.get("conclusion_no"),
                        "revision": docket.get("revision"),
                    }
                )
        events.sort(key=lambda e: (str(e.get("at", "")), int(e.get("id", 0))))
        return {
            "summary": summary,
            "dockets": [_draft_view(d, with_claims=False) for d in sorted(dockets, key=lambda r: int(r["id"]))],
            "claims": list(reversed(all_claims)),
            "conclusions": conclusions,
            "events": list(reversed(events[-50:])),
        }

    def _conclusion_board_entry(
        self,
        conclusion_no: str,
        case: dict[str, Any] | None,
        drafts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        draft_views = []
        for docket in sorted(drafts, key=lambda r: int(r.get("id", 0))):
            view = _draft_view(docket)
            latest_claim = docket.get("claims", [])[-1] if docket.get("claims") else None
            draft_views.append(
                {
                    "docket_id": docket["id"],
                    "docket_no": docket.get("docket_no"),
                    "revision": docket.get("revision"),
                    "revision_label": docket.get("revision_label", ""),
                    "status": docket.get("status"),
                    "submitted_by": docket.get("submitted_by"),
                    "submitted_at": docket.get("submitted_at"),
                    "remark": docket.get("remark", ""),
                    "snapshot": docket.get("snapshot", {}),
                    "missing_attachments": view["missing_attachments"],
                    "latest_claim": (
                        {
                            "claim_id": latest_claim.get("id"),
                            "receipt_no": latest_claim.get("receipt_no"),
                            "token": latest_claim.get("token"),
                            "reviewer": latest_claim.get("reviewer"),
                            "status": latest_claim.get("status"),
                            "claimed_at": latest_claim.get("claimed_at"),
                            "read_codes": latest_claim.get("read_codes", []),
                            "result": latest_claim.get("result"),
                            "opinion": latest_claim.get("opinion", ""),
                            "return_items": latest_claim.get("return_items", []),
                            "reviewed_at": latest_claim.get("reviewed_at"),
                        }
                        if latest_claim
                        else None
                    ),
                    "latest_verdict": docket.get("latest_verdict"),
                }
            )
        return {
            "conclusion_no": conclusion_no,
            "conclusion_id": (case or {}).get("id"),
            "owner": (case or {}).get("负责人", ""),
            "case_status": (case or {}).get("status", ""),
            "case_summary": (case or {}).get("结论摘要", ""),
            "case_attachments": (case or {}).get("附件清单", []),
            "supplements": (case or {}).get("附件补交记录", []),
            "drafts": draft_views,
        }

    # ---------- 负责人：送审（幂等）----------

    def submit(self, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, bool, str]:
        """返回 (docket 视图, 是否命中重复, 消息)。校验失败返回 (None, False, 原因)。"""
        conclusion_no = str(payload.get("conclusion_no") or "").strip()
        summary = str(payload.get("summary") or payload.get("结论摘要") or "").strip()
        snapshot = build_snapshot(payload)
        if not conclusion_no:
            return None, False, "缺少结论编号（如 C-41），无法送审"
        if not summary:
            return None, False, "缺少结论摘要，审阅联必须锁定本次送审摘要"
        if not snapshot["protocol"]["version"]:
            return None, False, "缺少方案版本（如 V2/V3），审阅联必须列出当时方案版本"
        if not snapshot["attachments"]:
            return None, False, "缺少数据附件，审阅联必须列出本次送审附件"

        fingerprint = snapshot_fingerprint(snapshot)
        idem_key = str(payload.get("idempotency_key") or payload.get("idem_key") or "").strip() or None

        with store.edit(DOCKET_MODULE):
            rows = store.rows(DOCKET_MODULE)
            # 1) 幂等键命中
            if idem_key:
                existing = next(
                    (r for r in rows if r.get("conclusion_no") == conclusion_no and r.get("idempotency_key") == idem_key),
                    None,
                )
                if existing is not None:
                    _append_event(
                        existing,
                        "提交重试",
                        str(payload.get("submitted_by") or existing.get("submitted_by") or "负责人"),
                        {"idempotency_key": idem_key, "message": "同一送审请求重试，仍只保留原审阅联"},
                    )
                    return _draft_view(existing), True, f"同一稿已送审，重试未重复建联：{existing['docket_no']}"
            # 2) 快照指纹命中（同一稿内容重复提交，即使没有幂等键也只保留一张联）
            existing = next(
                (
                    r
                    for r in rows
                    if r.get("conclusion_no") == conclusion_no and r.get("draft_fingerprint") == fingerprint
                ),
                None,
            )
            if existing is not None:
                _append_event(
                    existing,
                    "提交重试",
                    str(payload.get("submitted_by") or existing.get("submitted_by") or "负责人"),
                    {"draft_fingerprint": fingerprint, "message": "相同稿次内容重复提交，复用唯一审阅联"},
                )
                return _draft_view(existing), True, f"同一稿重复提交，仅保留一张可签收的联：{existing['docket_no']}"

            # 3) 新稿：确定稿次字母与联号
            requested_revision = str(payload.get("revision") or "").strip().upper()
            used_revisions = {
                str(r.get("revision", "")).upper()
                for r in rows
                if r.get("conclusion_no") == conclusion_no and r.get("revision")
            }
            if requested_revision and requested_revision not in used_revisions:
                revision = requested_revision
            elif requested_revision and requested_revision in used_revisions:
                revision = self._next_revision(used_revisions)
            else:
                revision = self._next_revision(used_revisions)
            docket_id = _next_id(rows)
            slug = code_slug(conclusion_no)
            docket_no = f"YL-{slug}-{revision}"
            docket = {
                "id": docket_id,
                "docket_no": docket_no,
                "conclusion_no": conclusion_no,
                "conclusion_id": payload.get("conclusion_id"),
                "revision": revision,
                "revision_label": str(payload.get("revision_label") or f"{revision} 稿送审").strip(),
                "draft_fingerprint": fingerprint,
                "idempotency_key": idem_key,
                "status": DOCKET_STATUS_PENDING,
                "submitted_by": str(payload.get("submitted_by") or "负责人").strip(),
                "submitted_at": now_text(),
                "remark": str(payload.get("remark") or "").strip(),
                "snapshot": snapshot,
                "claims": [],
                "events": [],
                "latest_verdict": None,
            }
            _append_event(
                docket,
                "送审",
                docket["submitted_by"],
                {
                    "docket_no": docket_no,
                    "revision": revision,
                    "protocol_version": snapshot["protocol"]["version"],
                    "attachments": [a["code"] for a in snapshot["attachments"]],
                    "message": f"审阅联 {docket_no} 已发出，锁定 {snapshot['protocol']['version']} 方案、本次摘要与附件",
                },
            )
            rows.append(docket)
            return _draft_view(docket), False, f"审阅联 {docket_no} 已发出，等待同行评审领取签收"

    @staticmethod
    def _next_revision(used: set[str]) -> str:
        for code in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if code not in used:
                return code
        return f"R{len(used) + 1}"

    # ---------- 评审员：领取（独立领件记录/回执）----------

    def claim(self, docket_id: int, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
        reviewer = str(payload.get("reviewer") or "").strip()
        if not reviewer:
            return None, None, "领取须填写评审员姓名，用于生成领件回执"
        claim_key = str(payload.get("claim_key") or "").strip() or None
        with store.edit(DOCKET_MODULE):
            docket = store.find(DOCKET_MODULE, docket_id)
            if docket is None:
                return None, None, f"审阅联 {docket_id} 不存在或已归档"
            if claim_key:
                existing_claim = next((c for c in docket.get("claims", []) if c.get("claim_key") == claim_key), None)
                if existing_claim is not None:
                    return deepcopy(existing_claim), _draft_view(docket), "领件回执已存在，按原回执恢复审阅"
            claim_id = max((int(c.get("id", 0)) for c in docket.get("claims", [])), default=0) + 1
            claim = {
                "id": claim_id,
                "receipt_no": f"LJ-{code_slug(docket['conclusion_no'])}-{docket['revision']}-{claim_id:03d}",
                "token": secrets.token_hex(16),
                "claim_key": claim_key,
                "reviewer": reviewer,
                "reviewer_role": str(payload.get("reviewer_role") or "同行评审员").strip(),
                "claimed_at": now_text(),
                "status": DOCKET_STATUS_REVIEWING,
                "read_codes": [],
                "read_log": [],
                "opinion": "",
                "result": None,
                "return_items": [],
                "reviewed_at": None,
            }
            docket.setdefault("claims", []).append(claim)
            if docket.get("status") == DOCKET_STATUS_PENDING:
                docket["status"] = DOCKET_STATUS_REVIEWING
            _append_event(
                docket,
                "领取",
                reviewer,
                {
                    "receipt_no": claim["receipt_no"],
                    "message": f"评审员 {reviewer} 凭领件视图签收 {docket['docket_no']}（{docket['revision']} 稿）",
                },
            )
            return deepcopy(claim), _draft_view(docket), f"已领取 {docket['docket_no']}，回执号 {claim['receipt_no']}"

    # ---------- 评审员：阅读进度（断线后可接着读）----------

    def progress(
        self, docket_id: int, claim_id: int, payload: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, str]:
        with store.edit(DOCKET_MODULE):
            docket = store.find(DOCKET_MODULE, docket_id)
            if docket is None:
                return None, f"审阅联 {docket_id} 不存在"
            claim = self._find_claim(docket, claim_id)
            if claim is None:
                return None, f"领件记录 {claim_id} 不存在，请凭回执重新领取"
            codes = list(payload.get("read_codes") or [])
            single = str(payload.get("attachment_code") or "").strip()
            if single:
                codes.append(single)
            codes = [str(c).strip() for c in codes if str(c).strip()]
            name_by_code = {a.get("code"): a.get("name", "") for a in docket.get("snapshot", {}).get("attachments", [])}
            new_codes: list[str] = []
            for code in codes:
                if code not in claim.setdefault("read_codes", []):
                    claim["read_codes"].append(code)
                    new_codes.append(code)
                    claim.setdefault("read_log", []).append(
                        {"code": code, "name": name_by_code.get(code, code), "at": now_text()}
                    )
            claim["status"] = DOCKET_STATUS_REVIEWING
            if docket.get("status") == DOCKET_STATUS_PENDING:
                docket["status"] = DOCKET_STATUS_REVIEWING
            if new_codes or payload.get("note"):
                _append_event(
                    docket,
                    "阅读进度",
                    claim.get("reviewer", "评审员"),
                    {
                        "claim_id": claim_id,
                        "read_codes": claim["read_codes"],
                        "new_codes": new_codes,
                        "message": f"已读材料：{('、'.join(new_codes)) if new_codes else '进度更新'}",
                        "note": str(payload.get("note") or ""),
                    },
                )
            return deepcopy(claim), "阅读进度已保存，断线重连后可按回执恢复"

    # ---------- 评审员：提交意见 / 退回补件（同步结论待审清单）----------

    def verdict(
        self, docket_id: int, claim_id: int, payload: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
        raw_result = str(payload.get("result") or "").strip()
        result = RESULT_ALIASES.get(raw_result)
        if result is None:
            return None, None, "评审结果必须是「通过」或「退回补件」"
        opinion = str(payload.get("opinion") or "").strip()
        return_items = payload.get("return_items") or []
        if isinstance(return_items, str):
            return_items = [return_items]
        return_items = [str(x).strip() for x in return_items if str(x).strip()]
        single_item = str(payload.get("return_item") or "").strip()
        if single_item:
            return_items.append(single_item)
        if result == DOCKET_STATUS_RETURNED and not opinion and not return_items:
            return None, None, "退回补件须填写评审意见或逐项注明欠缺的材料（缺哪一件）"

        with store.edit(DOCKET_MODULE):
            docket = store.find(DOCKET_MODULE, docket_id)
            if docket is None:
                return None, None, f"审阅联 {docket_id} 不存在"
            claim = self._find_claim(docket, claim_id)
            if claim is None:
                return None, None, f"领件记录 {claim_id} 不存在，请凭回执恢复后再提交"
            if claim.get("result") is not None:
                return (
                    None,
                    None,
                    f"回执 {claim['receipt_no']} 已提交过「{claim['result']}」，同一条领件记录不能重复提交结论",
                )
            claim["result"] = result
            claim["status"] = result
            claim["opinion"] = opinion
            claim["return_items"] = return_items
            claim["reviewed_at"] = now_text()
            docket["status"] = DOCKET_STATUS_APPROVED if result == "通过" else DOCKET_STATUS_RETURNED
            docket["latest_verdict"] = {
                "claim_id": claim_id,
                "receipt_no": claim["receipt_no"],
                "reviewer": claim.get("reviewer"),
                "result": result,
                "opinion": opinion,
                "return_items": return_items,
                "at": claim["reviewed_at"],
            }
            event_type = "提交意见" if result == "通过" else "退回补件"
            _append_event(
                docket,
                event_type,
                claim.get("reviewer", "评审员"),
                {
                    "claim_id": claim_id,
                    "receipt_no": claim["receipt_no"],
                    "result": result,
                    "opinion": opinion,
                    "return_items": return_items,
                    "message": (
                        f"评审员提交「{result}」，针对 {docket['docket_no']}（{docket['revision']} 稿）"
                        + (f"；退回材料：{'、'.join(return_items)}" if return_items else "")
                    ),
                },
            )
            return deepcopy(claim), _draft_view(docket), (
                f"评审结果「{result}」已同步到结论待审清单（{docket['docket_no']}，{docket['revision']} 稿）"
            )

    # ---------- 负责人：回原案卷补交欠缺附件 ----------

    def supplement(self, conclusion_no: str, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
        conclusion_no = str(conclusion_no or "").strip()
        name = str(payload.get("name") or payload.get("附件名称") or "").strip()
        if not conclusion_no:
            return None, "缺少结论编号"
        if not name:
            return None, "请填写补交附件的名称（须能看出补的是哪一件）"
        by = str(payload.get("by") or payload.get("负责人") or "负责人").strip()
        note = str(payload.get("note") or "").strip()
        code = str(payload.get("code") or "").strip()
        record: dict[str, Any] | None = None
        with store.edit("conclusion"):
            rows = store.rows("conclusion")
            case = next((r for r in rows if str(r.get("结论编号", "")).casefold() == conclusion_no.casefold()), None)
            if case is None:
                return None, f"原案卷 {conclusion_no} 不存在，请先在实验结论中登记该结论编号"
            if not code:
                code = f"SUP-{len(case.get('附件补交记录', [])) + 1:02d}"
            item = {
                "code": code,
                "name": name,
                "kind": str(payload.get("kind") or "补交附件").strip(),
                "draft": str(payload.get("draft") or "").strip(),
                "available": True,
                "state": "补交已到件",
                "note": note,
            }
            case.setdefault("附件清单", []).append(item)
            record = {"code": code, "name": name, "by": by, "at": now_text(), "note": note}
            case.setdefault("附件补交记录", []).append(record)
            case["数据附件"] = f"{case.get('数据附件', '')}；补交：{name}".strip("；")
        # 在对应审阅联上留痕（优先指定联，否则取该结论最近一张被退回的联）
        with store.edit(DOCKET_MODULE):
            drows = store.rows(DOCKET_MODULE)
            target_id = payload.get("target_docket_id")
            target = None
            if target_id is not None:
                target = store.find(DOCKET_MODULE, int(target_id))
            if target is None:
                returned = [
                    d
                    for d in drows
                    if d.get("conclusion_no") == conclusion_no and d.get("status") == DOCKET_STATUS_RETURNED
                ]
                if returned:
                    target = sorted(returned, key=lambda d: int(d["id"]))[-1]
            if target is not None:
                _append_event(
                    target,
                    "补交附件",
                    by,
                    {
                        "code": code,
                        "name": name,
                        "note": note,
                        "message": f"负责人回原案卷 {conclusion_no} 补交附件：{name}（联 {target['docket_no']}）",
                    },
                )
        return record, f"已在原案卷 {conclusion_no} 补交附件「{name}」"

    # ---------- 演示场景重置 ----------

    def reset_c41(self) -> dict[str, Any]:
        """把审阅联域恢复到题面开场：C-41 旧稿 A 已发出、A-2 在途、林岚已领件读到 A-1。"""
        from app.review_scenario import CASE_FILE, PROTOCOL_V2, PROTOCOL_V3

        with store.edit(DOCKET_MODULE):
            store.rows(DOCKET_MODULE)  # ensure active records loaded
            rows = store.rows(DOCKET_MODULE)
            rows.clear()
            rows.append(build_seed_docket_a())
        with store.edit("conclusion"):
            rows = store.rows("conclusion")
            replaced = False
            for index, row in enumerate(rows):
                if row.get("结论编号") == CONCLUSION_NO:
                    rows[index] = deepcopy(CASE_FILE)
                    replaced = True
                    break
            if not replaced:
                rows.append(deepcopy(CASE_FILE))
        with store.edit("protocol"):
            rows = store.rows("protocol")
            for seed_proto in (PROTOCOL_V2, PROTOCOL_V3):
                if not any(
                    r.get("方案编号") == seed_proto["方案编号"] and r.get("方案版本") == seed_proto["方案版本"]
                    for r in rows
                ):
                    next_id = max((int(r.get("id", 0)) for r in rows), default=0) + 1
                    proto = deepcopy(seed_proto)
                    proto["id"] = next_id
                    rows.append(proto)
        return self.board()

    @staticmethod
    def _find_claim(docket: dict[str, Any], claim_id: int) -> dict[str, Any] | None:
        return next((c for c in docket.get("claims", []) if int(c.get("id", -1)) == int(claim_id)), None)


review_docket_service = ConclusionReviewDocketService()
