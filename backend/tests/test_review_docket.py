"""C-41 结论审阅联端到端场景测试。

覆盖题面验收脚本的全部不变量：
1. 首次送审（V2 + 附件 A）重试两次只产生一张旧稿联；
2. 领取后凭回执恢复，看到原摘要与 A，并能指出在途缺件 A-2；
3. 同编号提交更正版 B（V3 + 附件 B）后，旧联快照不被 B 污染；
4. 新稿有独立领件记录，旧稿退回后结论待审清单收到针对旧稿的退回，
   新稿仍可被下一次领取；
5. 负责人回原案卷补交欠缺附件。
"""
from __future__ import annotations

import json
from contextlib import closing

import pytest

from app.review_scenario import SUBMIT_A, SUBMIT_B, canonical_submit_payload
from app.seed import SEED_ROWS
from app.services.review_docket import review_docket_service as svc
from app.store import store


@pytest.fixture
def isolated_db(tmp_path):
    """把全局 store 切到临时 sqlite，并重建表与种子，测试结束还原路径。"""
    original_path = store.path
    store.path = tmp_path / "c41-review.sqlite3"
    with closing(store.connect()) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS modules (name TEXT PRIMARY KEY, records TEXT NOT NULL)"
        )
        db.executemany(
            "INSERT OR IGNORE INTO modules VALUES (?,?)",
            [(name, json.dumps(rows, ensure_ascii=False)) for name, rows in SEED_ROWS.items()],
        )
    yield store
    store.path = original_path


def _clear_review_dockets():
    """清空审阅联集合，模拟验收脚本从零送审的干净起点。"""
    with store.edit("cr_docket"):
        store.rows("cr_docket").clear()


class TestC41ReviewDocketScenario:
    def test_seed_opening_world_has_missing_a2_and_resume_receipt(self, isolated_db):
        board = svc.board()
        c41 = next(c for c in board["conclusions"] if c["conclusion_no"] == "C-41")
        assert len(c41["drafts"]) == 1
        draft_a = c41["drafts"][0]
        assert draft_a["revision"] == "A"
        assert draft_a["snapshot"]["protocol"]["version"] == "V2"
        assert "原稿摘要 A" in draft_a["snapshot"]["summary"]
        missing_names = " ".join(m["name"] for m in draft_a["missing_attachments"])
        assert "A-2" in missing_names and "平行样复核记录" in missing_names
        # 林岚的已领回执可凭令牌恢复原稿
        claim, docket = svc.claim_by_token("c41a-linlan-receipt-9f3a2c7e")
        assert claim is not None and claim["reviewer"] == "林岚"
        assert claim["read_codes"] == ["A-1"]
        assert docket["revision"] == "A"
        assert docket["snapshot"]["protocol"]["version"] == "V2"

    def test_first_submission_retried_twice_yields_one_docket(self, isolated_db):
        _clear_review_dockets()
        payload = canonical_submit_payload("A")
        results = [svc.submit(payload) for _ in range(3)]  # 首次 + 重试两次
        docket_ids = {d["id"] for d, _, _ in results if d}
        assert len(docket_ids) == 1
        assert all(duplicated for _, duplicated, _ in results[1:])
        items, total = svc.list_dockets(conclusion_no="C-41")
        assert total == 1
        assert items[0]["revision"] == "A"
        # 重试留下审计事件，但联只有一张
        detail = svc.get_docket(items[0]["id"])
        assert sum(e["type"] == "提交重试" for e in detail["events"]) == 2

    def test_claim_resume_shows_original_summary_and_a_and_names_missing_piece(self, isolated_db):
        _clear_review_dockets()
        docket, _, _ = svc.submit(canonical_submit_payload("A"))
        claim, docket_view, message = svc.claim(docket["id"], {"reviewer": "评审员-周珩"})
        assert claim is not None and claim["receipt_no"].startswith("LJ-C41-A-")
        assert "已领取" in message
        # 断线后凭回执令牌恢复
        restored_claim, restored_docket = svc.claim_by_token(claim["token"])
        assert restored_claim["id"] == claim["id"]
        snap = restored_docket["snapshot"]
        assert snap["protocol"]["version"] == "V2"
        assert "原稿摘要 A" in snap["summary"]
        codes = [a["code"] for a in snap["attachments"]]
        assert "A-1" in codes and "A-2" in codes
        missing = restored_docket["missing_attachments"]
        assert len(missing) == 1
        assert missing[0]["code"] == "A-2"
        assert "平行样复核记录" in missing[0]["name"]
        # 找不到令牌时明确报错（服务层返回 None，路由层 404 文案）
        assert svc.claim_by_token("not-a-real-token") == (None, None)

    def test_corrected_b_does_not_pollute_old_docket_and_has_independent_claim(self, isolated_db):
        _clear_review_dockets()
        docket_a, _, _ = svc.submit(canonical_submit_payload("A"))
        claim_a, _, _ = svc.claim(docket_a["id"], {"reviewer": "林岚"})
        # 负责人用同一结论编号提交更正版 B（V3 + 附件 B）
        docket_b, duplicated_b, msg_b = svc.submit(canonical_submit_payload("B"))
        assert duplicated_b is False
        assert docket_b["id"] != docket_a["id"]
        assert docket_b["revision"] == "B"
        assert "V3" in docket_b["snapshot"]["protocol"]["version"]
        assert "更正版摘要 B" in docket_b["snapshot"]["summary"]
        assert [a["code"] for a in docket_b["snapshot"]["attachments"]] == ["B-1", "B-2", "B-3"]
        # 继续读旧联 A：仍是 V2 + 原摘要 + A，绝不能读到 B
        old = svc.get_docket(docket_a["id"])
        assert old["snapshot"]["protocol"]["version"] == "V2"
        assert "原稿摘要 A" in old["snapshot"]["summary"]
        old_blob = json.dumps(old["snapshot"], ensure_ascii=False)
        assert "V3" not in old_blob and "附件B" not in old_blob and "B-1" not in old_blob
        # B 有独立领件记录
        claim_b, docket_b_view, _ = svc.claim(docket_b["id"], {"reviewer": "林岚"})
        assert claim_b["token"] != claim_a["token"]
        assert claim_b["receipt_no"] != claim_a["receipt_no"]
        a_claims = svc.list_claims(docket_id=docket_a["id"])
        b_claims = svc.list_claims(docket_id=docket_b["id"])
        assert [c["receipt_no"] for c in a_claims] == [claim_a["receipt_no"]]
        assert [c["receipt_no"] for c in b_claims] == [claim_b["receipt_no"]]

    def test_return_old_draft_syncs_to_board_while_new_draft_stays_claimable(self, isolated_db):
        _clear_review_dockets()
        docket_a, _, _ = svc.submit(canonical_submit_payload("A"))
        claim_a, _, _ = svc.claim(docket_a["id"], {"reviewer": "林岚"})
        svc.submit(canonical_submit_payload("B"))
        # 评审员在旧稿 A 的回执上退回旧附件、注明缺件
        returned_claim, returned_docket, msg = svc.verdict(
            docket_a["id"],
            claim_a["id"],
            {
                "result": "退回补件",
                "opinion": "附件 A-2 平行样复核记录在途未到，无法核对平行样偏差，请补齐旧稿 A 缺件。",
                "return_items": ["附件A-2：平行样复核记录.pdf"],
            },
        )
        assert returned_claim["result"] == "退回补件"
        assert returned_docket["status"] == "退回补件"
        assert "同步到结论待审清单" in msg
        # 结论待审清单收到针对旧稿 A 的退回
        board = svc.board()
        c41 = next(c for c in board["conclusions"] if c["conclusion_no"] == "C-41")
        by_rev = {d["revision"]: d for d in c41["drafts"]}
        assert by_rev["A"]["status"] == "退回补件"
        assert by_rev["A"]["latest_verdict"]["result"] == "退回补件"
        assert "A-2" in by_rev["A"]["latest_verdict"]["return_items"][0]
        # 新稿 B 仍是待领取，可供下一次领取
        assert by_rev["B"]["status"] == "待领取"
        assert by_rev["B"]["latest_claim"] is None
        claim_b, docket_b, claim_msg = svc.claim(by_rev["B"]["docket_id"], {"reviewer": "评审员-顾池"})
        assert claim_b is not None and "已领取" in claim_msg
        assert docket_b["revision"] == "B"
        # 旧回执恢复后仍显示退回结论与旧稿快照
        rc, rd = svc.claim_by_token(claim_a["token"])
        assert rc["result"] == "退回补件"
        assert rd["revision"] == "A" and rd["snapshot"]["protocol"]["version"] == "V2"

    def test_owner_supplements_missing_attachment_to_original_case_file(self, isolated_db):
        _clear_review_dockets()
        docket_a, _, _ = svc.submit(canonical_submit_payload("A"))
        claim_a, _, _ = svc.claim(docket_a["id"], {"reviewer": "林岚"})
        svc.verdict(
            docket_a["id"],
            claim_a["id"],
            {"result": "退回补件", "opinion": "缺 A-2", "return_items": ["附件A-2：平行样复核记录.pdf"]},
        )
        record, msg = svc.supplement(
            "C-41",
            {"name": "附件A-2：平行样复核记录（补交件）.pdf", "by": "沈知行", "note": "快递已到，回原案卷补交"},
        )
        assert record is not None and "补交" in msg
        board = svc.board()
        c41 = next(c for c in board["conclusions"] if c["conclusion_no"] == "C-41")
        assert any("A-2" in s["name"] for s in c41["supplements"])
        assert any(a["code"] == record["code"] or "A-2" in a["name"] for a in c41["case_attachments"])
        # 补交事件留痕到被退回的旧联
        detail = svc.get_docket(docket_a["id"])
        assert any(e["type"] == "补交附件" for e in detail["events"])
        # 旧联快照保持送审时模样：A-2 仍是在途缺件记录，不被补交改写
        missing = detail["missing_attachments"]
        assert any(m["code"] == "A-2" for m in missing)

    def test_same_draft_different_retry_keys_still_one_docket(self, isolated_db):
        _clear_review_dockets()
        payload = dict(SUBMIT_A)
        payload["idempotency_key"] = "retry-key-1"
        d1, dup1, _ = svc.submit(payload)
        payload["idempotency_key"] = "retry-key-2"  # 换键但内容完全相同
        d2, dup2, _ = svc.submit(payload)
        assert d1["id"] == d2["id"] and dup2 is True
        items, total = svc.list_dockets(conclusion_no="C-41")
        assert total == 1

    def test_validation_rejects_incomplete_submission_and_duplicate_verdict(self, isolated_db):
        _clear_review_dockets()
        bad, _, msg = svc.submit({"conclusion_no": "C-41", "summary": "", "protocol_version": "V2"})
        assert bad is None and "摘要" in msg
        bad, _, msg = svc.submit(
            {"conclusion_no": "C-41", "summary": "x", "protocol_version": "", "attachments": [{"name": "A"}]}
        )
        assert bad is None and "方案版本" in msg
        docket, _, _ = svc.submit(canonical_submit_payload("A"))
        claim, _, _ = svc.claim(docket["id"], {"reviewer": "林岚"})
        svc.verdict(docket["id"], claim["id"], {"result": "通过", "opinion": "同意"})
        again, _, msg = svc.verdict(docket["id"], claim["id"], {"result": "通过", "opinion": "再提一次"})
        assert again is None and "已提交过" in msg

    def test_reset_restores_opening_world(self, isolated_db):
        svc.reset_c41()
        items, total = svc.list_dockets(conclusion_no="C-41")
        assert total == 1 and items[0]["revision"] == "A"
        claim, docket = svc.claim_by_token("c41a-linlan-receipt-9f3a2c7e")
        assert claim is not None and docket["status"] == "评审中"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
