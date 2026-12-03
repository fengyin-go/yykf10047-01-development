<template>
  <section class="page review-page" data-testid="review-docket-page">
    <header class="page-head">
      <div>
        <h2>结论审阅联</h2>
        <p class="page-desc">
          向同行评审展示结论案卷：每张审阅联在送审时锁定同一次的「结论摘要 · 方案版本 · 数据附件」快照；
          同一结论编号的不同稿次（如 C-41 旧稿 A 与更正版 B）各有独立联号与领件回执。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn" type="button" data-testid="reset-c41" :disabled="loading" @click="doReset">
          重置 C-41 演示场景
        </button>
      </div>
    </header>

    <div class="tab-bar" role="tablist" aria-label="结论审阅联视角">
      <button
        class="tab-btn"
        :class="{ active: tab === 'owner' }"
        role="tab"
        :aria-selected="tab === 'owner'"
        data-testid="tab-owner"
        type="button"
        @click="switchTab('owner')"
      >
        案卷与送审（负责人）
      </button>
      <button
        class="tab-btn"
        :class="{ active: tab === 'reviewer' }"
        role="tab"
        :aria-selected="tab === 'reviewer'"
        data-testid="tab-reviewer"
        type="button"
        @click="switchTab('reviewer')"
      >
        领件视图（同行评审）
        <span v-if="board?.summary.pending_claim" class="tab-count">{{ board.summary.pending_claim }}</span>
      </button>
    </div>

    <p v-if="pageMessage" class="page-message" :class="pageMessage.ok ? 'ok' : 'error'" data-testid="review-message" role="status">
      {{ pageMessage.text }}
    </p>
    <p v-if="loadError" class="error-text" role="alert">审阅联数据读取失败：{{ loadError }}
      <button class="link" type="button" @click="refreshAll">重试</button>
    </p>

    <!-- ================= 负责人视角 ================= -->
    <template v-if="tab === 'owner'">
      <div class="owner-grid">
        <div class="owner-main">
          <!-- 送审表单 -->
          <section class="panel" data-testid="submit-panel">
            <div class="panel-head">
              <h3>发起送审（生成可签收的审阅联）</h3>
              <div class="sample-buttons">
                <button class="btn small" type="button" data-testid="fill-sample-a" @click="fillScenario('A')">
                  载入 C-41 旧稿 A（V2 + 附件A）
                </button>
                <button class="btn small" type="button" data-testid="fill-sample-b" @click="fillScenario('B')">
                  载入 C-41 更正版 B（V3 + 附件B）
                </button>
              </div>
            </div>
            <form class="submit-form" data-testid="submit-docket-form" @submit.prevent="doSubmit">
              <div class="form-grid">
                <label class="create-field">
                  <span>结论编号 *</span>
                  <input v-model="form.conclusion_no" data-testid="submit-conclusion-no" placeholder="如 C-41" required />
                </label>
                <label class="create-field">
                  <span>稿次（A=旧稿，B=更正版）</span>
                  <input v-model="form.revision" data-testid="submit-revision" placeholder="A / B，留空自动顺延" />
                </label>
                <label class="create-field">
                  <span>送审负责人</span>
                  <input v-model="form.submitted_by" data-testid="submit-submitted-by" />
                </label>
                <label class="create-field">
                  <span>幂等键（重试去重，可留空按内容指纹去重）</span>
                  <input v-model="form.idempotency_key" data-testid="submit-idempotency-key" placeholder="同一稿重试请保持一致" />
                </label>
                <label class="create-field span-2">
                  <span>结论摘要（同联快照，送审后不可变）*</span>
                  <textarea v-model="form.summary" rows="3" data-testid="submit-summary" required></textarea>
                </label>
                <label class="create-field">
                  <span>方案编号</span>
                  <input v-model="form.protocol_no" data-testid="submit-protocol-no" placeholder="FA-C41" />
                </label>
                <label class="create-field">
                  <span>方案版本 *（当时版本，如 V2/V3）</span>
                  <input v-model="form.protocol_version" data-testid="submit-protocol-version" placeholder="V2" required />
                </label>
                <label class="create-field span-2">
                  <span>方案名称</span>
                  <input v-model="form.protocol_title" data-testid="submit-protocol-title" />
                </label>
                <label class="create-field span-2">
                  <span>送审说明</span>
                  <input v-model="form.remark" data-testid="submit-remark" />
                </label>
              </div>

              <div class="att-editor">
                <div class="att-editor-head">
                  <span>数据附件清单（同次送审附件；未到件/在途请取消“可读取”并注明状态）</span>
                  <button class="btn small" type="button" data-testid="add-attachment-row" @click="addAttRow">+ 添加附件</button>
                </div>
                <div
                  v-for="(att, index) in form.attachments"
                  :key="index"
                  class="att-row"
                  :data-testid="`submit-att-row-${index}`"
                >
                  <input v-model="att.code" class="att-code-input" data-testid="submit-att-code" placeholder="编号 A-1" />
                  <input v-model="att.name" class="att-name-input" data-testid="submit-att-name" placeholder="附件名称" />
                  <label class="att-check">
                    <input v-model="att.available" type="checkbox" data-testid="submit-att-available" />
                    可读取
                  </label>
                  <input v-model="att.state" class="att-state-input" data-testid="submit-att-state" placeholder="已到件/在途/缺失" />
                  <button class="link danger" type="button" data-testid="remove-attachment-row" @click="removeAttRow(index)">删除</button>
                </div>
              </div>

              <div class="page-actions">
                <button class="btn primary" type="submit" data-testid="submit-docket" :disabled="submitting">
                  {{ submitting ? '送审中…' : '发出审阅联' }}
                </button>
              </div>
            </form>
          </section>

          <!-- 原案卷 + 补交 -->
          <section v-if="c41Case" class="panel case-panel" data-testid="case-file-panel">
            <div class="panel-head">
              <h3>原案卷 {{ c41Case.conclusion_no }}（负责人持续维护）</h3>
              <span class="badge">{{ c41Case.case_status }}</span>
            </div>
            <dl class="case-meta">
              <div><dt>案卷负责人</dt><dd>{{ c41Case.owner || '—' }}</dd></div>
              <div class="span-2"><dt>案卷当前摘要</dt><dd>{{ c41Case.case_summary || '—' }}</dd></div>
            </dl>
            <ul class="case-attachments" data-testid="case-attachment-list">
              <li v-for="att in c41Case.case_attachments" :key="att.code + att.name" :data-testid="`case-att-${att.code}`">
                <span>{{ att.available ? '📄' : '⚠️' }}</span>
                <span class="case-att-name">{{ att.name }}</span>
                <span class="badge tiny" :class="att.available ? 'ok' : 'warn'">{{ att.state }}</span>
              </li>
            </ul>
            <div v-if="c41Case.supplements.length" class="supplement-log" data-testid="supplement-log">
              <strong>补交记录：</strong>
              <ul>
                <li v-for="s in c41Case.supplements" :key="s.at + s.name" data-testid="supplement-record">
                  {{ s.at }} {{ s.by }} 补交「{{ s.name }}」<span v-if="s.note">（{{ s.note }}）</span>
                </li>
              </ul>
            </div>
            <form class="supplement-form" data-testid="supplement-form" @submit.prevent="doSupplement">
              <span class="supplement-title">负责人回原案卷补交欠缺附件</span>
              <input v-model="suppForm.name" data-testid="supplement-name" placeholder="补交附件名称（如 附件A-2：平行样复核记录.pdf）" required />
              <input v-model="suppForm.note" data-testid="supplement-note" placeholder="说明（可选）" />
              <button class="btn primary" type="submit" data-testid="supplement-submit" :disabled="supplementing">
                {{ supplementing ? '补交中…' : '补交附件' }}
              </button>
            </form>
          </section>
        </div>

        <!-- 审阅联清单 -->
        <aside class="owner-side">
          <section class="panel docket-list-panel">
            <div class="panel-head">
              <h3>审阅联清单（{{ board?.summary.dockets ?? 0 }}）</h3>
            </div>
            <div class="docket-list" data-testid="docket-list">
              <article
                v-for="d in board?.dockets ?? []"
                :key="d.id"
                class="docket-card"
                :class="{ selected: selectedId === d.id }"
                :data-testid="`docket-row-${d.id}`"
                :data-conclusion-no="d.conclusion_no"
                :data-revision="d.revision"
                :data-status="d.status"
              >
                <div class="docket-card-head">
                  <strong data-testid="docket-card-no">{{ d.docket_no }}</strong>
                  <span class="badge" :data-status="d.status">{{ d.status }}</span>
                </div>
                <p class="docket-card-line">
                  <span class="chip">{{ d.conclusion_no }}</span>
                  <span class="chip protocol">方案 {{ d.snapshot.protocol.version || '未标注' }}</span>
                  <span class="chip">{{ d.snapshot.attachments.length }} 件附件</span>
                  <span v-if="d.missing_attachments.length" class="chip warn">缺 {{ d.missing_attachments.length }} 件</span>
                </p>
                <p class="docket-card-summary">{{ d.snapshot.summary }}</p>
                <div class="docket-card-foot">
                  <span class="muted">{{ d.submitted_at }} · {{ d.submitted_by }}</span>
                  <button class="link" type="button" :data-testid="`open-docket-${d.id}`" @click="openDocket(d.id)">
                    查看联档案
                  </button>
                </div>
              </article>
              <p v-if="!board?.dockets.length" class="empty-state">还没有审阅联，先在左侧发起送审。</p>
            </div>
          </section>
        </aside>
      </div>

      <ReviewDocketDetail
        v-if="selectedDocket"
        :key="`owner-${selectedDocket.id}`"
        :docket="selectedDocket"
        :reviewer="reviewer"
        mode="owner"
        @refresh="refreshAll"
        @close="closeDetail"
      />
    </template>

    <!-- ================= 评审员领件视角 ================= -->
    <template v-else>
      <section class="panel reviewer-bar-panel" data-testid="reviewer-bar">
        <label class="reviewer-field">
          <span>评审员身份（用于匹配我的领件回执）</span>
          <input v-model="reviewer" data-testid="reviewer-name" placeholder="如 林岚" @change="persistReviewer" />
        </label>
        <div class="resume-box">
          <span>断线恢复：粘贴领件回执令牌</span>
          <div class="resume-row">
            <input v-model="resumeToken" data-testid="resume-receipt-input" placeholder="回执令牌，如 c41a-linlan-receipt-…" />
            <button class="btn primary" type="button" data-testid="resume-receipt-btn" :disabled="resuming" @click="doResume">
              按已领回执恢复原稿
            </button>
          </div>
          <button class="link" type="button" data-testid="resume-seed-btn" @click="resumeSeed">
            使用 C-41 林岚的在途回执（LJ-C41-A-001）恢复
          </button>
        </div>
      </section>

      <div class="reviewer-grid">
        <div class="reviewer-side">
          <section class="panel">
            <div class="panel-head"><h3>可领取 / 审阅中的联</h3></div>
            <div class="docket-list">
              <article
                v-for="d in board?.dockets ?? []"
                :key="d.id"
                class="docket-card"
                :class="{ selected: selectedId === d.id }"
                :data-testid="`reviewer-docket-row-${d.id}`"
                :data-conclusion-no="d.conclusion_no"
                :data-revision="d.revision"
                :data-status="d.status"
              >
                <div class="docket-card-head">
                  <strong>{{ d.docket_no }}</strong>
                  <span class="badge" :data-status="d.status">{{ d.status }}</span>
                </div>
                <p class="docket-card-line">
                  <span class="chip">{{ d.conclusion_no }} · {{ d.revision }}</span>
                  <span class="chip protocol">方案 {{ d.snapshot.protocol.version || '未标注' }}</span>
                  <span v-if="d.missing_attachments.length" class="chip warn">缺 {{ d.missing_attachments.length }} 件</span>
                </p>
                <p class="docket-card-summary">{{ d.snapshot.summary }}</p>
                <div class="docket-card-foot">
                  <span class="muted">{{ d.submitted_by }} 送审</span>
                  <button class="btn small primary" type="button" :data-testid="`reviewer-open-${d.id}`" @click="openDocket(d.id)">
                    {{ d.status === '待领取' ? '领取并审阅' : '继续审阅' }}
                  </button>
                </div>
              </article>
            </div>
          </section>

          <section class="panel my-receipts" data-testid="my-receipts">
            <div class="panel-head"><h3>我的领件回执（{{ myReceipts.length }}）</h3></div>
            <p v-if="!myReceipts.length" class="empty-state">
              还没有以「{{ reviewer || '当前评审员' }}」名义领取的回执；领取后此处可断线恢复。
            </p>
            <ul v-else class="receipt-list">
              <li
                v-for="c in myReceipts"
                :key="`${c.docket_id}-${c.id}`"
                :data-testid="`my-receipt-${c.docket_id}-${c.id}`"
              >
                <div>
                  <strong>{{ c.receipt_no }}</strong>
                  <span class="muted">{{ c.docket_no }}（{{ c.revision }} 稿）· {{ c.status }}</span>
                  <span v-if="c.result" class="badge" :data-status="c.result">{{ c.result }}</span>
                </div>
                <button
                  class="link"
                  type="button"
                  :data-testid="`resume-claim-${c.docket_id}-${c.id}`"
                  @click="resumeClaim(c)"
                >
                  恢复原稿审阅
                </button>
              </li>
            </ul>
          </section>
        </div>

        <div class="reviewer-main">
          <ReviewDocketDetail
            v-if="selectedDocket"
            :key="`reviewer-${selectedDocket.id}-${anchorToken || 'default'}`"
            :docket="selectedDocket"
            :reviewer="reviewer"
            mode="reviewer"
            :anchor-token="anchorToken || undefined"
            @refresh="refreshAll"
            @close="closeDetail"
          />
          <section v-else class="panel empty-detail" data-testid="reviewer-empty">
            <h3>领件视图</h3>
            <p>从左侧选择一张审阅联，核对同次送审的摘要、方案版本与附件后签收领取；</p>
            <p>若材料缺失（如 C-41 旧稿 A 的附件 A-2 在途），联内会逐项指出缺哪一件，可直接「退回补件」并注明材料。</p>
            <p>领取回执保存在服务端：刷新页面或重新联网后，用回执令牌即可恢复原稿与已读进度。</p>
          </section>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import ReviewDocketDetail from '@/components/ReviewDocketDetail.vue'
import {
  claimByToken,
  getDocket,
  getReviewBoard,
  resetC41,
  submitDocket,
  supplementAttachment,
  type Docket,
  type ReviewBoard,
  type ReviewClaim,
} from '@/api/review-docket'
import { C41_OWNER, C41_REVIEWER, SCENARIO_A, SCENARIO_B } from '@/data/review-scenario'

type TabKey = 'owner' | 'reviewer'
type AttRow = { code: string; name: string; available: boolean; state: string; note: string }

const route = useRoute()
const router = useRouter()

const tab = ref<TabKey>('owner')
const board = ref<ReviewBoard | null>(null)
const loadError = ref('')
const loading = ref(false)
const submitting = ref(false)
const supplementing = ref(false)
const resuming = ref(false)
const pageMessage = ref<{ ok: boolean; text: string } | null>(null)

const reviewer = ref(localStorage.getItem('cr.reviewer') || C41_REVIEWER)
const resumeToken = ref('')

const selectedDocket = ref<Docket | null>(null)
const selectedId = ref<number | null>(null)
const anchorToken = ref('')

const form = reactive({
  conclusion_no: 'C-41',
  revision: 'A',
  submitted_by: C41_OWNER,
  idempotency_key: '',
  remark: '',
  summary: '',
  protocol_no: 'FA-C41',
  protocol_version: 'V2',
  protocol_title: '',
  attachments: [
    { code: 'A-1', name: '附件A-1：C-41 首轮观测数据.csv', available: true, state: '已到件', note: '' },
  ] as AttRow[],
})

const suppForm = reactive({ name: '', note: '' })

const c41Case = computed(() => {
  const conclusions = board.value?.conclusions ?? []
  return conclusions.find((c) => c.conclusion_no === 'C-41') ?? conclusions[0] ?? null
})

const myReceipts = computed<ReviewClaim[]>(() =>
  (board.value?.claims ?? []).filter((c) => c.reviewer === reviewer.value.trim()),
)

function flash(ok: boolean, text: string) {
  pageMessage.value = { ok, text }
}

function switchTab(next: TabKey) {
  tab.value = next
  router.replace({ query: { ...route.query, tab: next } }).catch(() => undefined)
}

function persistReviewer() {
  localStorage.setItem('cr.reviewer', reviewer.value)
}

async function loadBoard() {
  loading.value = true
  loadError.value = ''
  try {
    board.value = await getReviewBoard()
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : '读取失败'
  } finally {
    loading.value = false
  }
}

async function refreshAll() {
  await loadBoard()
  if (selectedId.value != null) {
    try {
      selectedDocket.value = await getDocket(selectedId.value)
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : '联详情读取失败'
    }
  }
}

async function openDocket(id: number, token = '') {
  selectedId.value = id
  anchorToken.value = token
  try {
    selectedDocket.value = await getDocket(id)
    if (token) {
      const claim = selectedDocket.value.claims.find((c) => c.token === token)
      if (claim) reviewer.value = claim.reviewer
    }
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '审阅联打开失败')
  }
}

function closeDetail() {
  selectedDocket.value = null
  selectedId.value = null
  anchorToken.value = ''
}

function fillScenario(which: 'A' | 'B') {
  const src = which === 'A' ? SCENARIO_A : SCENARIO_B
  form.conclusion_no = src.conclusion_no
  form.revision = src.revision ?? ''
  form.submitted_by = src.submitted_by ?? C41_OWNER
  form.idempotency_key = src.idempotency_key ?? ''
  form.remark = src.remark ?? ''
  form.summary = src.summary
  form.protocol_no = src.protocol?.no ?? ''
  form.protocol_version = src.protocol?.version ?? ''
  form.protocol_title = src.protocol?.title ?? ''
  form.attachments = (src.attachments ?? []).map((raw) => {
    const a = raw as { code?: string; name?: string; available?: boolean; state?: string; note?: string }
    return {
      code: a.code ?? '',
      name: a.name ?? '',
      available: a.available ?? true,
      state: a.state ?? (a.available === false ? '缺失' : '已到件'),
      note: a.note ?? '',
    }
  })
  flash(true, which === 'A' ? '已填入旧稿 A 标准送审内容（V2 + 附件 A，含在途 A-2）' : '已填入更正版 B 标准送审内容（V3 + 附件 B）')
}

function addAttRow() {
  form.attachments.push({ code: '', name: '', available: true, state: '已到件', note: '' })
}

function removeAttRow(index: number) {
  form.attachments.splice(index, 1)
}

async function doSubmit() {
  submitting.value = true
  pageMessage.value = null
  try {
    const payload = {
      conclusion_no: form.conclusion_no.trim(),
      summary: form.summary.trim(),
      revision: form.revision.trim() || undefined,
      submitted_by: form.submitted_by.trim() || C41_OWNER,
      idempotency_key: form.idempotency_key.trim() || undefined,
      remark: form.remark.trim(),
      protocol: {
        no: form.protocol_no.trim(),
        version: form.protocol_version.trim(),
        title: form.protocol_title.trim(),
      },
      attachments: form.attachments
        .filter((a) => a.name.trim())
        .map((a) => ({
          code: a.code.trim(),
          name: a.name.trim(),
          available: a.available,
          state: a.state.trim() || (a.available ? '已到件' : '缺失'),
          note: a.note.trim(),
        })),
    }
    const res = await submitDocket(payload)
    flash(true, `${res.message}${res.duplicated ? '（幂等命中：未重复建联）' : ''}`)
    await loadBoard()
    await openDocket(res.docket.id)
    tab.value = 'owner'
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '送审失败')
  } finally {
    submitting.value = false
  }
}

async function doSupplement() {
  if (!c41Case.value) return
  supplementing.value = true
  pageMessage.value = null
  try {
    const res = await supplementAttachment(c41Case.value.conclusion_no, {
      name: suppForm.name.trim(),
      note: suppForm.note.trim(),
      by: form.submitted_by.trim() || C41_OWNER,
    })
    flash(true, res.message)
    suppForm.name = ''
    suppForm.note = ''
    await refreshAll()
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '补交失败')
  } finally {
    supplementing.value = false
  }
}

async function doResume() {
  const token = resumeToken.value.trim()
  if (!token) {
    flash(false, '请粘贴领件回执令牌')
    return
  }
  resuming.value = true
  try {
    const res = await claimByToken(token)
    reviewer.value = res.receipt.reviewer
    persistReviewer()
    tab.value = 'reviewer'
    anchorToken.value = token
    selectedId.value = res.docket.id
    selectedDocket.value = res.docket
    flash(true, `已按回执 ${res.receipt.receipt_no} 恢复 ${res.docket.docket_no}（${res.docket.revision} 稿）原稿审阅`)
    await loadBoard()
  } catch (error) {
    flash(false, error instanceof Error ? error.message : '回执恢复失败')
  } finally {
    resuming.value = false
  }
}

function resumeSeed() {
  resumeToken.value = 'c41a-linlan-receipt-9f3a2c7e'
  void doResume()
}

function resumeClaim(c: ReviewClaim) {
  if (c.token) {
    resumeToken.value = c.token
    tab.value = 'reviewer'
    void openDocket(c.docket_id ?? selectedId.value ?? 0, c.token)
  }
}

async function doReset() {
  loading.value = true
  try {
    const res = await resetC41()
    board.value = res.board
    closeDetail()
    resumeToken.value = ''
    flash(true, res.message)
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : '重置失败'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await loadBoard()
  const q = route.query
  if (q.tab === 'reviewer') tab.value = 'reviewer'
  const receiptToken = typeof q.receipt === 'string' ? q.receipt : ''
  const docketId = typeof q.docket === 'string' ? Number(q.docket) : NaN
  if (receiptToken) {
    resumeToken.value = receiptToken
    await doResume()
  } else if (Number.isFinite(docketId) && docketId > 0) {
    await openDocket(docketId)
  }
})

// 避免 router 未使用告警（保留实例便于后续导航扩展）
void router
</script>

<style scoped>
.review-page { max-width: 1480px; }
.tab-bar { display: flex; gap: 8px; margin: 6px 0 14px; flex-wrap: wrap; }
.tab-btn {
  border: 1px solid var(--border); background: #fff; color: #344e40; border-radius: 999px;
  padding: 9px 20px; font-size: 14px; cursor: pointer; min-height: 40px;
}
.tab-btn.active { background: #173c32; border-color: #173c32; color: #fff; font-weight: 700; }
.tab-count {
  display: inline-block; min-width: 20px; padding: 0 6px; margin-left: 6px; border-radius: 999px;
  background: #c2701c; color: #fff; font-size: 12px; line-height: 20px;
}
.page-message { border-radius: 8px; padding: 10px 14px; font-size: 13px; margin: 0 0 12px; }
.page-message.ok { background: #eaf6ee; color: #1d6b3a; border: 1px solid #bfe0cb; }
.page-message.error { background: #fdecec; color: #b42318; border: 1px solid #f3c2bd; }
.panel {
  background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; margin-bottom: 14px;
}
.panel-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.panel-head h3 { margin: 0; font-size: 16px; color: #163e32; }
.sample-buttons { display: flex; gap: 8px; flex-wrap: wrap; }
.btn.small { min-height: 32px; padding: 4px 12px; font-size: 12px; }
.owner-grid { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(300px, 1fr); gap: 14px; align-items: start; }
.owner-side { position: sticky; top: 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-grid .span-2 { grid-column: 1 / -1; }
.submit-form textarea, .supplement-form input { font: inherit; }
.submit-form textarea { width: 100%; border: 1px solid #9eafa4; border-radius: 6px; padding: 8px; resize: vertical; }
.att-editor { margin-top: 12px; border: 1px dashed var(--border); border-radius: 8px; padding: 10px 12px; background: #fafcf9; }
.att-editor-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); margin-bottom: 8px; flex-wrap: wrap; }
.att-row { display: grid; grid-template-columns: 90px minmax(0, 1fr) auto 110px auto; gap: 8px; align-items: center; margin-bottom: 8px; }
.att-row input[type='text'], .att-row input:not([type]) {
  width: 100%; border: 1px solid #9eafa4; border-radius: 6px; padding: 7px 8px; font-size: 12px;
}
.att-check { display: flex; align-items: center; gap: 4px; font-size: 12px; white-space: nowrap; }
.link.danger { color: #b42318; }
.case-meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 14px; margin: 0 0 10px; }
.case-meta dt { font-size: 12px; color: var(--muted); }
.case-meta dd { margin: 2px 0 0; font-size: 13px; line-height: 1.6; }
.case-meta .span-2 { grid-column: 1 / -1; }
.case-attachments { list-style: none; margin: 0 0 10px; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.case-attachments li { display: flex; align-items: center; gap: 8px; font-size: 13px; background: #f8faf7; border: 1px solid var(--border); border-radius: 6px; padding: 6px 10px; flex-wrap: wrap; }
.case-att-name { flex: 1; min-width: 0; word-break: break-all; }
.badge.tiny { padding: 0 8px; font-size: 11px; }
.badge.ok { background: #e3f2e8; color: #1d6b3a; border-color: #bfe0cb; }
.badge.warn { background: #fdeede; color: #9a5b13; border-color: #f0d3ac; }
.supplement-log { background: #f1f6ef; border-radius: 8px; padding: 8px 12px; font-size: 12px; margin-bottom: 10px; }
.supplement-log ul { margin: 6px 0 0; padding-left: 18px; }
.supplement-form { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(160px, 1fr) auto; gap: 8px; align-items: center; }
.supplement-title { grid-column: 1 / -1; font-size: 13px; font-weight: 700; color: #163e32; }
.supplement-form input { border: 1px solid #9eafa4; border-radius: 6px; padding: 8px; font-size: 13px; min-width: 0; }
.docket-list { display: flex; flex-direction: column; gap: 10px; max-height: 70vh; overflow-y: auto; padding-right: 2px; }
.docket-card { border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; background: #fbfcfa; cursor: default; }
.docket-card.selected { border-color: #175849; box-shadow: 0 0 0 2px rgb(23 60 50 / 12%); }
.docket-card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.docket-card-head strong { font-size: 14px; font-family: 'IBM Plex Mono', monospace; }
.docket-card-line { display: flex; gap: 6px; flex-wrap: wrap; margin: 8px 0 6px; }
.chip { font-size: 11px; background: #e6ede7; color: #344e40; border-radius: 999px; padding: 1px 9px; }
.chip.protocol { background: #173c32; color: #fff; }
.chip.warn { background: #fdeede; color: #9a5b13; }
.docket-card-summary { font-size: 12px; color: #50665e; line-height: 1.6; margin: 0 0 8px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.docket-card-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 12px; }
.muted { color: var(--muted); }
.reviewer-bar-panel { display: grid; grid-template-columns: minmax(220px, 0.8fr) minmax(0, 1.4fr); gap: 18px; align-items: end; }
.reviewer-field span, .resume-box > span { display: block; font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.reviewer-field input, .resume-row input { width: 100%; border: 1px solid #9eafa4; border-radius: 6px; padding: 9px; font-size: 13px; }
.resume-row { display: flex; gap: 8px; }
.resume-row input { flex: 1; min-width: 0; }
.resume-box .link { margin-top: 6px; font-size: 12px; }
.reviewer-grid { display: grid; grid-template-columns: minmax(320px, 420px) minmax(0, 1fr); gap: 14px; align-items: start; }
.my-receipts .receipt-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.receipt-list li { display: flex; justify-content: space-between; align-items: center; gap: 10px; border: 1px solid var(--border); border-radius: 8px; padding: 9px 12px; background: #fbfcfa; flex-wrap: wrap; }
.receipt-list li > div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.receipt-list strong { font-family: 'IBM Plex Mono', monospace; font-size: 13px; }
.empty-detail { text-align: center; color: var(--muted); padding: 48px 24px; }
.empty-detail h3 { color: #163e32; }
.empty-detail p { font-size: 13px; line-height: 1.8; }
.empty-state { text-align: center; color: var(--muted); font-size: 13px; padding: 18px 8px; }
@media (max-width: 1100px) {
  .owner-grid, .reviewer-grid { grid-template-columns: 1fr; }
  .owner-side { position: static; }
  .docket-list { max-height: none; }
  .reviewer-bar-panel { grid-template-columns: 1fr; }
}
@media (max-width: 720px) {
  .form-grid, .case-meta, .supplement-form { grid-template-columns: 1fr; }
  .att-row { grid-template-columns: 1fr 1fr; }
  .att-name-input { grid-column: 1 / -1; order: 2; }
  .supplement-form .btn { grid-column: 1 / -1; }
  .resume-row { flex-direction: column; }
}
</style>
