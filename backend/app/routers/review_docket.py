"""结论审阅联接口：送审、联视图、领件回执、断线恢复、评审结论与补件。

路由在资源路由 /api/{module} 之前注册（见 app.routers.ROUTERS），
固定前缀 /api/conclusion-review 不会被通用模块路由吞掉。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.services.review_docket import review_docket_service as service

router = APIRouter(prefix="/api/conclusion-review", tags=["结论审阅联"])


class SubmissionPayload(BaseModel):
    conclusion_no: str
    summary: str
    revision: str | None = None
    revision_label: str | None = None
    submitted_by: str | None = "负责人"
    remark: str | None = ""
    conclusion_id: int | None = None
    idempotency_key: str | None = None
    protocol: dict[str, Any] | None = None
    protocol_no: str | None = None
    protocol_version: str | None = None
    protocol_title: str | None = None
    attachments: list[Any] = Field(default_factory=list)


class ClaimPayload(BaseModel):
    reviewer: str
    reviewer_role: str | None = "同行评审员"
    claim_key: str | None = None


class ProgressPayload(BaseModel):
    read_codes: list[str] = Field(default_factory=list)
    attachment_code: str | None = None
    note: str | None = ""


class VerdictPayload(BaseModel):
    result: str
    opinion: str | None = ""
    return_items: list[str] = Field(default_factory=list)
    return_item: str | None = None


class SupplementPayload(BaseModel):
    name: str
    code: str | None = None
    kind: str | None = "补交附件"
    by: str | None = "负责人"
    note: str | None = ""
    draft: str | None = ""
    target_docket_id: int | None = None


@router.get("/board")
def review_board() -> dict[str, Any]:
    """结论待审清单：原案卷、各稿次审阅联、领件回执与最新退回。"""
    return service.board()


@router.get("/dockets")
def list_dockets(
    conclusion_no: str | None = Query(default=None),
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    items, total = service.list_dockets(
        conclusion_no=conclusion_no, status=status, keyword=keyword, page=page, size=size
    )
    return {"items": items, "total": total, "page": page, "size": size}


@router.post("/submissions")
def submit_docket(payload: SubmissionPayload) -> dict[str, Any]:
    docket, duplicated, message = service.submit(payload.model_dump())
    if docket is None:
        raise HTTPException(status_code=400, detail=message)
    return {"ok": True, "message": message, "duplicated": duplicated, "docket": docket}


@router.get("/dockets/{docket_id}")
def get_docket(docket_id: int) -> dict[str, Any]:
    docket = service.get_docket(docket_id)
    if docket is None:
        raise HTTPException(status_code=404, detail=f"审阅联 {docket_id} 不存在或已归档")
    return docket


@router.post("/dockets/{docket_id}/claims")
def claim_docket(docket_id: int, payload: ClaimPayload) -> dict[str, Any]:
    claim, docket, message = service.claim(docket_id, payload.model_dump())
    if claim is None or docket is None:
        raise HTTPException(status_code=404 if "不存在" in message else 400, detail=message)
    return {"ok": True, "message": message, "receipt": claim, "docket": docket}


@router.get("/claims")
def list_claims(
    reviewer: str | None = Query(default=None),
    docket_id: int | None = Query(default=None),
    conclusion_no: str | None = Query(default=None),
) -> dict[str, Any]:
    items = service.list_claims(reviewer=reviewer, docket_id=docket_id, conclusion_no=conclusion_no)
    return {"items": items, "total": len(items)}


@router.get("/claims/by-token/{token}")
def claim_by_token(token: str) -> dict[str, Any]:
    claim, docket = service.claim_by_token(token)
    if claim is None or docket is None:
        raise HTTPException(
            status_code=404,
            detail="领件回执不存在或已失效，无法恢复原稿审阅；请在领件视图重新领取对应审阅联",
        )
    return {"ok": True, "receipt": claim, "docket": docket}


@router.post("/dockets/{docket_id}/claims/{claim_id}/progress")
def update_progress(docket_id: int, claim_id: int, payload: ProgressPayload) -> dict[str, Any]:
    claim, message = service.progress(docket_id, claim_id, payload.model_dump())
    if claim is None:
        raise HTTPException(status_code=404 if "不存在" in message else 400, detail=message)
    return {"ok": True, "message": message, "receipt": claim}


@router.post("/dockets/{docket_id}/claims/{claim_id}/verdict")
def submit_verdict(docket_id: int, claim_id: int, payload: VerdictPayload) -> dict[str, Any]:
    claim, docket, message = service.verdict(docket_id, claim_id, payload.model_dump())
    if claim is None or docket is None:
        status_code = 404 if "不存在" in message else 400
        raise HTTPException(status_code=status_code, detail=message)
    return {"ok": True, "message": message, "receipt": claim, "docket": docket}


@router.post("/conclusions/{conclusion_no}/supplements")
def supplement_attachment(conclusion_no: str, payload: SupplementPayload) -> dict[str, Any]:
    record, message = service.supplement(conclusion_no, payload.model_dump())
    if record is None:
        raise HTTPException(status_code=404 if "不存在" in message else 400, detail=message)
    return {"ok": True, "message": message, "supplement": record}


@router.post("/demo/reset-c41")
def reset_c41_scenario() -> dict[str, Any]:
    """恢复题面开场场景（旧稿 A 联 + 林岚回执 + C-41 案卷与 V2/V3 方案）。"""
    return {"ok": True, "message": "C-41 审阅联演示场景已重置为开场状态", "board": service.reset_c41()}
