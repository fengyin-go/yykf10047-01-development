<template>
  <article class="docket-detail" data-testid="docket-detail" :data-docket-id="docket.id" :data-revision="docket.revision">
    <header class="detail-head">
      <div>
        <div class="detail-title-row">
          <h3 data-testid="docket-no">{{ docket.docket_no }}</h3>
          <span class="badge" :data-status="docket.status">{{ docket.status }}</span>
          <span v-if="docket.revision_label" class="badge ghost">{{ docket.revision_label }}</span>
        </div>
        <p class="detail-meta">
          结论编号 <strong data-testid="docket-conclusion-no">{{ docket.conclusion_no }}</strong>
          ｜送审人 {{ docket.submitted_by }}｜送审时间 {{ docket.submitted_at }}
        </p>
        <p v-if="docket.remark" class="detail-remark">{{ docket.remark }}</p>
      </div>
      <button class="btn ghost" type="button" data-testid="close-detail" @click="$emit('close')">收起联视图</button>
    </header>

    <!-- 同次送审快照：摘要 / 方案版本 / 附件必须来自同一联 -->
    <section class="snapshot-card" data-testid="snapshot-card">
      <h4>本次送审快照（同联锁定，不随原案卷后续修改变化）</h4>
      <dl class="snapshot-grid">
        <div class="snapshot-block" data-testid="docket-snapshot-summary-block">
          <dt>结论摘要（{{ docket.revision }} 稿）</dt>
          <dd data-testid="docket-snapshot-summary" class="summary-text">{{ docket.snapshot.summary }}</dd>
        </div>
        <div class="snapshot-block" data-testid="docket-snapshot-protocol-block">
          <dt>当时方案版本</dt>
          <dd data-testid="docket-snapshot-protocol">
            <span class="protocol-version">{{ docket.snapshot.protocol.version || '未标注版本' }}</span>
            <span class="protocol-no">{{ docket.snapshot.protocol.no }}</span>
            <span v-if="docket.snapshot.protocol.title" class="protocol-title">{{ docket.snapshot.protocol.title }}</span>
            <span v-if="docket.snapshot.protocol.approved_at" class="protocol-date">批准日期 {{ docket.snapshot.protocol.approved_at }}</span>
          </dd>
        </div>
      </dl>

      <div class="attachments-head">
        <h4>数据附件（{{ docket.snapshot.attachments.length }} 件）</h4>
        <span class="snapshot-lock">🔒 附件清单为送审当时快照</span>
      </div>
      <ul class="attachment-list" data-testid="docket-attachments">
        <li
          v-for="att in docket.snapshot.attachments"
          :key="att.code"
          class="attachment-item"
          :data-testid="`attachment-${att.code}`"
          :data-available="String(att.available)"
        >
          <span class="att-icon" :class="{ missing: !att.available }">{{ att.available ? '📄' : '⚠️' }}</span>
          <div class="att-body">
            <div class="att-name">{{ att.name }}</div>
            <div class="att-meta">
              <span class="att-code">编号 {{ att.code }}</span>
              <span class="badge tiny" :class="att.available ? 'ok' : 'warn'" data-testid="attachment-state">
                {{ att.state || (att.available ? '已到件' : '缺失') }}
              </span>
              <span v-if="att.note" class="att-note">{{ att.note }}</span>
            </div>
          </div>
          <button
            v-if="mode === 'reviewer' && activeClaim && att.available && !activeClaim.read_codes.includes(att.code)"
            class="btn small"
            type="button"
            :data-testid="`mark-read-${att.code}`"
            :disabled="busy"
            @click="markRead(att.code)"
          >
            标记已读
          </button>
          <span v-else-if="activeClaim && activeClaim.read_codes.includes(att.code)" class="read-done">✓ 已读</span>
        </li>
      </ul>

      <div v-if="docket.missing_attachments.length" class="missing-banner" data-testid="missing-materials" role="alert">
        <strong>找不到材料，缺 {{ docket.missing_attachments.length }} 一件：</strong>
        <ul>
          <li v-for="m in docket.missing_attachments" :key="m.code" :data-testid="`missing-attachment-${m.code}`">
            <span class="missing-code">{{ m.code }}</span>
            <span class="missing-name">{{ m.name }}</span>
            <span class="missing-reason">（{{ m.state }}：{{ m.reason }}）</span>
          </li>
        </ul>
        <p class="missing-hint">评审员可在下方「退回补件」中逐项要求负责人补交；负责人回 C-41 原案卷补交。</p>
      </div>
    </section>

    <!-- 评审员领件 / 回执 / 意见 -->
    <section v-if="mode === 'reviewer'" class="claim-card" data-testid="claim-card">
      <h4>领件签收与评审意见（领件视图）</h4>

      <div v-if="!activeClaim" class="claim-start">
        <p class="hint-text">
          当前评审员 <strong>{{ reviewer }}</strong> 尚未领取本联。领取后生成独立领件回执，
          断线/重新联网可凭回执号或令牌恢复本稿审阅。
        </p>
        <button
          class="btn primary large"
          type="button"
          data-testid="claim-submit"
          :disabled="busy || !reviewer.trim()"
          @click="doClaim"
        >
          领取并签收本审阅联
        </button>
        <p v-if="!reviewer.trim()" class="error-text">请先在领件视图顶部填写评审员姓名</p>
      </div>

      <template v-else>
        <div class="receipt-card" data-testid="claim-receipt" :data-receipt-no="activeClaim.receipt_no">
          <div class="receipt-row">
            <span class="receipt-label">领件回执号</span>
            <strong data-testid="receipt-no">{{ activeClaim.receipt_no }}</strong>
            <span class="badge ok">{{ activeClaim.status }}</span>
          </div>
          <div class="receipt-row">
            <span class="receipt-label">领取人</span>
            <span>{{ activeClaim.reviewer }}（{{ activeClaim.reviewer_role || '同行评审员' }}）</span>
            <span class="receipt-label">领取时间</span>
            <span>{{ activeClaim.claimed_at }}</span>
          </div>
          <div class="receipt-row token-row">
            <span class="receipt-label">恢复令牌</span>
            <code data-testid="receipt-token">{{ activeClaim.token }}</code>
            <button class="link" type="button" data-testid="copy-token" @click="copyToken">复制</button>
          </div>
          <div class="receipt-progress">
            已读材料：
            <span v-if="!activeClaim.read_codes.length" class="muted">暂无（部分资料已读到时可在附件上标记）</span>
            <span v-for="code in activeClaim.read_codes" :key="code" class="read-chip" data-testid="read-chip">{{ code }}</span>
          </div>
        </div>

        <!-- 已提交结论 -->
        <div v-if="activeClaim.result" class="verdict-result" :class="activeClaim.result === '通过' ? 'pass' : 'return'" data-testid="verdict-result">
          <h5>已提交评审结论：{{ activeClaim.result }}</h5>
          <p v-if="activeClaim.opinion" class="verdict-opinion" data-testid="verdict-opinion-text">{{ activeClaim.opinion }}</p>
          <ul v-if="activeClaim.return_items.length" class="return-items" data-testid="return-items-list">
            <li v-for="item in activeClaim.return_items" :key="item">{{ item }}</li>
          </ul>
          <p class="muted">提交时间 {{ activeClaim.reviewed_at }}；结果已同步到实验结论页的结论待审清单（针对 {{ docket.docket_no }} 旧稿）。</p>
        </div>

        <!-- 填写意见 -->
        <form v-else class="verdict-form" data-testid="verdict-form" @submit.prevent="doVerdict">
          <label class="verdict-choice">
            <span>评审结论</span>
            <div class="choice-row" role="radiogroup" aria-label="评审结论">
              <button
                type="button"
                class="choice-btn"
                :class="{ active: verdictResult === '通过' }"
                data-testid="verdict-result-通过"
                @click="verdictResult = '通过'"
              >
                ✅ 同意通过
              </button>
              <button
                type="button"
                class="choice-btn warn"
                :class="{ active: verdictResult === '退回补件' }"
                data-testid="verdict-result-退回补件"
                @click="verdictResult = '退回补件'"
              >
                ↩️ 退回补件
              </button>
            </div>
          </label>
          <label class="create-field">
            <span>评审意见</span>
            <textarea
              v-model="opinion"
              rows="3"
              data-testid="verdict-opinion"
              :placeholder="verdictResult === '退回补件' ? '说明退回原因，例如：附件 A-2 平行样复核记录在途缺失，请补齐。' : '填写评审意见（通过时可留空）'"
            ></textarea>
          </label>
          <label v-if="verdictResult === '退回补件'" class="create-field">
            <span>退回材料清单（每行一件，须指出缺哪一件）</span>
            <textarea
              v-model="returnItemsText"
              rows="3"
              data-testid="return-item-input"
              placeholder="附件A-2：平行样复核记录.pdf"
            ></textarea>
          </label>
          <div class="page-actions">
            <button class="btn primary" type="submit" data-testid="verdict-submit" :disabled="busy || !verdictResult">
              {{ busy ? '提交中…' : '提交评审意见并同步结论页' }}
            </button>
          </div>
        </form>
      </template>
    </section>

    <!-- 负责人视角：领件记录只读 -->
    <section v-else class="claim-card" data-testid="owner-claims">
      <h4>领件记录（{{ docket.claims.length }} 条，每稿独立回执）</h4>
      <p v-if="!docket.claims.length" class="hint-text">本联尚未被领取。</p>
      <ul v-else class="claim-log-list">
        <li v-for="c in docket.claims" :key="c.id" class="claim-log-item" :data-testid="`docket-claim-${c.id}`">
          <strong>{{ c.receipt_no }}</strong>
          <span>{{ c.reviewer }} · {{ c.status }} · 领取于 {{ c.claimed_at }}</span>
          <span v-if="c.result" class="badge" :data-status="c.result">{{ c.result }}</span>
        </li>
      </ul>
    </section>

    <!-- 流转时间线 -->
    <section class="events-card">
      <h4>审阅流转记录</h4>
      <ol class="event-timeline" data-testid="docket-events">
        <li v-for="e in docket.events" :key="e.id" class="event-item" :data-type="e.type">
          <span class="event-at">{{ e.at }}</span>
          <span class="event-type">{{ e.type }}</span>
          <span class="event-actor">{{ e.actor }}</span>
          <span class="event-message">{{ eventMessage(e) }}</span>
        </li>
      </ol>
    </section>

    <p v-if="actionMessage" class="inline-message" :class="{ ok: actionOk, error: !actionOk }" data-testid="detail-message">
      {{ actionMessage }}
    </p>
  </article>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import {
  claimDocket,
  saveProgress,
  submitVerdict,
  type Docket,
  type ReviewClaim,
} from '@/api/review-docket'

const props = defineProps<{
  docket: Docket
  reviewer: string
  mode: 'owner' | 'reviewer'
  anchorToken?: string
}>()

const emit = defineEmits<{
  (e: 'refresh'): void
  (e: 'close'): void
}>()

const busy = ref(false)
const actionMessage = ref('')
const actionOk = ref(true)
const activeClaimId = ref<number | null>(null)
const verdictResult = ref<'通过' | '退回补件' | ''>('')
const opinion = ref('')
const returnItemsText = ref('')

const activeClaim = computed<ReviewClaim | null>(() => {
  const claims = props.docket.claims ?? []
  if (activeClaimId.value != null) {
    return claims.find((c) => c.id === activeClaimId.value) ?? null
  }
  if (props.anchorToken) {
    return claims.find((c) => c.token === props.anchorToken) ?? null
  }
  return claims
    .filter((c) => c.reviewer === props.reviewer)
    .sort((a, b) => b.id - a.id)[0] ?? null
})

watch(
  () => props.docket.id,
  () => {
    activeClaimId.value = null
    verdictResult.value = ''
    opinion.value = ''
    returnItemsText.value = ''
    actionMessage.value = ''
  },
)

watch(
  () => props.anchorToken,
  (token) => {
    if (token) {
      const claim = props.docket.claims.find((c) => c.token === token)
      if (claim) activeClaimId.value = claim.id
    }
  },
  { immediate: true },
)

function flash(ok: boolean, text: string) {
  actionOk.value = ok
  actionMessage.value = text
}

async function doClaim() {
  if (!props.reviewer.trim()) {
    flash(false, '请先填写评审员姓名')
    return
  }
  busy.value = true
  actionMessage.value = ''
  try {
    const res = await claimDocket(props.docket.id, { reviewer: props.reviewer.trim() })
    activeClaimId.value = res.receipt.id
    flash(true, res.message)
    emit('refresh')
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '领取失败')
  } finally {
    busy.value = false
  }
}

async function markRead(code: string) {
  if (!activeClaim.value) return
  busy.value = true
  try {
    const res = await saveProgress(props.docket.id, activeClaim.value.id, { attachment_code: code })
    flash(true, res.message)
    emit('refresh')
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '进度保存失败')
  } finally {
    busy.value = false
  }
}

async function doVerdict() {
  if (!activeClaim.value || !verdictResult.value) return
  const items = returnItemsText.value
    .split(/[\n;；]+/)
    .map((s) => s.trim())
    .filter(Boolean)
  if (verdictResult.value === '退回补件' && !opinion.value.trim() && !items.length) {
    flash(false, '退回补件须填写意见或逐项注明欠缺的材料')
    return
  }
  busy.value = true
  try {
    const res = await submitVerdict(props.docket.id, activeClaim.value.id, {
      result: verdictResult.value,
      opinion: opinion.value.trim(),
      return_items: items,
    })
    flash(true, res.message)
    emit('refresh')
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '意见提交失败')
  } finally {
    busy.value = false
  }
}

async function copyToken() {
  const token = activeClaim.value?.token ?? ''
  try {
    await navigator.clipboard.writeText(token)
    flash(true, '恢复令牌已复制')
  } catch {
    flash(false, `请手动复制令牌：${token}`)
  }
}

function eventMessage(e: Docket['events'][number]): string {
  const detail = e.detail as { message?: string }
  return detail?.message ?? ''
}
</script>

<style scoped>
.docket-detail {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
  margin-top: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.detail-head { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; flex-wrap: wrap; }
.detail-title-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.detail-title-row h3 { margin: 0; font-size: 20px; letter-spacing: -0.01em; }
.detail-meta { margin: 6px 0 0; font-size: 13px; color: var(--muted); }
.detail-remark { margin: 6px 0 0; font-size: 13px; color: #344e40; }
.badge {
  display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
  background: #e6ede7; color: #344e40; border: 1px solid var(--border); white-space: nowrap;
}
.badge.ghost { background: transparent; color: var(--muted); font-weight: 500; }
.badge.ok { background: #e3f2e8; color: #1d6b3a; border-color: #bfe0cb; }
.badge.warn { background: #fdeede; color: #9a5b13; border-color: #f0d3ac; }
.badge.tiny { padding: 0 8px; font-size: 11px; }
.snapshot-card, .claim-card, .events-card {
  border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; background: #fbfcfa;
}
.snapshot-card h4, .claim-card h4, .events-card h4 { margin: 0 0 10px; font-size: 15px; color: #163e32; }
.snapshot-grid { display: grid; grid-template-columns: 1.4fr 1fr; gap: 12px; margin: 0; }
.snapshot-block { background: #fff; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }
.snapshot-block dt { font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.snapshot-block dd { margin: 0; font-size: 13px; line-height: 1.7; }
.summary-text { white-space: pre-wrap; }
.protocol-version {
  display: inline-block; background: #173c32; color: #fff; border-radius: 6px;
  padding: 1px 10px; font-weight: 700; margin-right: 8px; font-family: 'IBM Plex Mono', monospace;
}
.protocol-no { font-weight: 700; margin-right: 8px; }
.protocol-title { display: block; color: #344e40; }
.protocol-date { display: block; color: var(--muted); font-size: 12px; }
.attachments-head { display: flex; align-items: center; justify-content: space-between; margin: 14px 0 8px; gap: 8px; flex-wrap: wrap; }
.attachments-head h4 { margin: 0; }
.snapshot-lock { font-size: 12px; color: var(--muted); }
.attachment-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.attachment-item {
  display: flex; align-items: center; gap: 10px; background: #fff; border: 1px solid var(--border);
  border-radius: 8px; padding: 10px 12px;
}
.attachment-item[data-available='false'] { border-color: #e3b783; background: #fff8ef; }
.att-icon { font-size: 20px; }
.att-body { flex: 1; min-width: 0; }
.att-name { font-size: 13px; font-weight: 600; word-break: break-all; }
.att-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 4px; font-size: 12px; color: var(--muted); }
.att-note { flex-basis: 100%; }
.read-done { font-size: 12px; color: #1d6b3a; white-space: nowrap; }
.btn.small { min-height: 32px; padding: 3px 10px; font-size: 12px; }
.btn.large { min-height: 44px; padding: 8px 22px; font-size: 15px; }
.missing-banner {
  margin-top: 12px; border: 1px solid #e0a458; background: #fff4e3; color: #7a4a12;
  border-radius: 8px; padding: 10px 14px; font-size: 13px;
}
.missing-banner ul { margin: 6px 0; padding-left: 18px; }
.missing-banner li { margin: 4px 0; }
.missing-code { font-family: 'IBM Plex Mono', monospace; font-weight: 700; margin-right: 6px; }
.missing-hint { margin: 6px 0 0; font-size: 12px; }
.hint-text { font-size: 13px; color: #344e40; line-height: 1.7; margin: 0 0 12px; }
.receipt-card { border: 1px dashed #708c70; background: #f1f6ef; border-radius: 8px; padding: 12px 14px; margin-bottom: 14px; }
.receipt-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; margin-bottom: 6px; }
.receipt-label { color: var(--muted); font-size: 12px; min-width: 64px; }
.token-row code { background: #1e293b; color: #d7f0dd; padding: 2px 8px; border-radius: 5px; font-size: 12px; word-break: break-all; }
.receipt-progress { font-size: 12px; color: #344e40; display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
.read-chip { background: #dce9cc; color: #163e32; border-radius: 999px; padding: 1px 10px; font-size: 12px; font-family: monospace; }
.verdict-form { display: flex; flex-direction: column; gap: 12px; }
.verdict-choice span { display: block; font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.choice-row { display: flex; gap: 10px; flex-wrap: wrap; }
.choice-btn {
  border: 1px solid var(--border); background: #fff; border-radius: 8px; padding: 8px 18px; cursor: pointer;
  font-size: 14px; min-height: 40px;
}
.choice-btn.active { border-color: #175849; background: #e3efe8; color: #163e32; font-weight: 700; box-shadow: inset 0 0 0 1px #175849; }
.choice-btn.warn.active { border-color: #b45309; background: #fdeede; color: #92400e; box-shadow: inset 0 0 0 1px #b45309; }
.verdict-form textarea { width: 100%; border: 1px solid #9eafa4; border-radius: 6px; padding: 8px; font: inherit; resize: vertical; }
.verdict-result { border-radius: 8px; padding: 12px 14px; border: 1px solid; }
.verdict-result.pass { background: #eaf6ee; border-color: #bfe0cb; }
.verdict-result.return { background: #fdf1e3; border-color: #f0d3ac; }
.verdict-result h5 { margin: 0 0 6px; font-size: 15px; }
.verdict-opinion { margin: 4px 0; font-size: 13px; line-height: 1.7; white-space: pre-wrap; }
.return-items { margin: 6px 0; padding-left: 20px; font-size: 13px; }
.muted { color: var(--muted); font-size: 12px; }
.claim-log-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.claim-log-item { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; background: #fff; border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; font-size: 13px; }
.event-timeline { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.event-item { display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; font-size: 12px; border-left: 3px solid #cfdbd5; padding: 4px 10px; background: #fff; border-radius: 0 6px 6px 0; }
.event-item[data-type='退回补件'] { border-left-color: #c2701c; }
.event-item[data-type='送审'] { border-left-color: #175849; }
.event-item[data-type='领取'] { border-left-color: #1f6feb; }
.event-at { color: var(--muted); font-family: monospace; }
.event-type { font-weight: 700; color: #163e32; min-width: 64px; }
.event-actor { color: #344e40; }
.event-message { color: #50665e; flex-basis: 100%; }
.inline-message { margin: 0; font-size: 13px; padding: 8px 12px; border-radius: 6px; }
.inline-message.ok { background: #eaf6ee; color: #1d6b3a; }
.inline-message.error { background: #fdecec; color: #b42318; }
@media (max-width: 860px) {
  .snapshot-grid { grid-template-columns: 1fr; }
}
</style>
