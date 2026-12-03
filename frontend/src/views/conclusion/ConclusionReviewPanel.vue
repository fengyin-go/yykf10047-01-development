<template>
  <section class="conclusion-review-board" data-testid="conclusion-review-board">
    <header class="crb-head">
      <div>
        <h3>结论审阅联 · 结论待审清单</h3>
        <p class="crb-desc">
          每张联锁定同次送审的摘要、方案版本与附件；评审退回按稿次（旧稿 A / 更正版 B）回执到本清单。
        </p>
      </div>
      <div class="crb-actions">
        <button class="btn primary" type="button" data-testid="open-review-docket" @click="goView()">
          打开结论审阅联视图
        </button>
        <button class="btn" type="button" data-testid="open-claim-view" @click="goClaimView">
          进入领件视图
        </button>
      </div>
    </header>

    <p v-if="state === 'loading'" class="crb-state">正在读取审阅联同步结果…</p>
    <p v-else-if="state === 'error'" class="crb-state error-text" role="alert">
      审阅清单读取失败：{{ error }} <button class="link" type="button" @click="load">重试</button>
    </p>

    <div v-else class="crb-table-scroll">
      <table class="data-table crb-table">
        <thead>
          <tr>
            <th>结论编号</th>
            <th>稿次 / 审阅联</th>
            <th>方案版本</th>
            <th>结论摘要（送审快照）</th>
            <th>数据附件</th>
            <th>联状态</th>
            <th>评审结果（针对该稿）</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="conclusion in board?.conclusions ?? []" :key="conclusion.conclusion_no">
            <tr
              v-for="draft in conclusion.drafts"
              :key="draft.docket_id"
              :data-testid="`board-row-${draft.docket_id}`"
              :data-conclusion-no="conclusion.conclusion_no"
              :data-revision="draft.revision"
              :data-status="draft.status"
            >
              <td>
                <strong>{{ conclusion.conclusion_no }}</strong>
                <span class="crb-owner">负责人：{{ conclusion.owner || '—' }}</span>
              </td>
              <td>
                <span class="crb-docket-no">{{ draft.docket_no }}</span>
                <span class="crb-revision">{{ draft.revision_label || `${draft.revision} 稿` }}</span>
              </td>
              <td><span class="crb-protocol">{{ draft.snapshot.protocol.version || '未标注' }}</span></td>
              <td class="crb-summary-cell">{{ draft.snapshot.summary }}</td>
              <td>
                <span v-for="att in draft.snapshot.attachments" :key="att.code" class="crb-att" :class="{ missing: !att.available }">
                  {{ att.available ? '📄' : '⚠️' }}{{ att.code }}
                </span>
                <span v-if="draft.missing_attachments.length" class="crb-missing" data-testid="board-missing">
                  缺：{{ draft.missing_attachments.map((m) => m.name).join('；') }}
                </span>
              </td>
              <td><span class="badge" :data-status="draft.status">{{ draft.status }}</span></td>
              <td>
                <template v-if="draft.latest_verdict">
                  <span
                    class="badge"
                    :class="draft.latest_verdict.result === '通过' ? 'ok' : 'warn'"
                    :data-testid="`board-return-${draft.docket_id}`"
                  >
                    {{ draft.latest_verdict.result }}
                  </span>
                  <span class="crb-verdict-meta">
                    {{ draft.latest_verdict.reviewer }} · {{ draft.latest_verdict.receipt_no }}
                  </span>
                  <span v-if="draft.latest_verdict.return_items.length" class="crb-return-items">
                    退回件：{{ draft.latest_verdict.return_items.join('；') }}
                  </span>
                  <span v-else-if="draft.latest_verdict.opinion" class="crb-return-items">{{ draft.latest_verdict.opinion }}</span>
                </template>
                <span v-else-if="draft.latest_claim" class="crb-verdict-meta">
                  {{ draft.latest_claim.reviewer }} 已领取（{{ draft.latest_claim.status }}）
                </span>
                <span v-else class="muted">待领取</span>
              </td>
              <td class="row-actions">
                <button class="link" type="button" :data-testid="`board-open-${draft.docket_id}`" @click="openDocket(draft.docket_id)">
                  查看联档案
                </button>
              </td>
            </tr>
          </template>
          <tr v-if="!board?.conclusions.some((c) => c.drafts.length)">
            <td colspan="8" class="empty-state">暂无送审中的结论审阅联，可在「结论审阅联」视图发起送审。</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="board" class="crb-foot">
      待领取 {{ board.summary.pending_claim }} ｜ 评审中 {{ board.summary.in_review }} ｜
      退回补件 {{ board.summary.returned }} ｜ 已通过 {{ board.summary.approved }} ｜
      缺件提示 {{ board.summary.missing_materials }} 项
    </p>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getReviewBoard, type ReviewBoard } from '@/api/review-docket'

const router = useRouter()
const board = ref<ReviewBoard | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')

async function load() {
  state.value = 'loading'
  try {
    board.value = await getReviewBoard()
    state.value = 'ready'
  } catch (e) {
    error.value = e instanceof Error ? e.message : '读取失败'
    state.value = 'error'
  }
}

function goView() {
  router.push({ path: '/conclusion-review' })
}

function goClaimView() {
  router.push({ path: '/conclusion-review', query: { tab: 'reviewer' } })
}

function openDocket(id: number) {
  router.push({ path: '/conclusion-review', query: { docket: String(id) } })
}

onMounted(load)
</script>

<style scoped>
.conclusion-review-board {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px 18px;
  margin: 14px 0 18px;
  border-top: 3px solid #175849;
}
.crb-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.crb-head h3 { margin: 0 0 4px; font-size: 17px; color: #163e32; }
.crb-desc { margin: 0; font-size: 12px; color: var(--muted); max-width: 720px; line-height: 1.6; }
.crb-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.crb-state { font-size: 13px; color: var(--muted); padding: 12px 0; }
.crb-table-scroll { overflow-x: auto; margin-top: 12px; border: 1px solid var(--border); border-radius: 10px; }
.crb-table { min-width: 1100px; }
.crb-table th { background: #e6ede7; }
.crb-owner { display: block; font-size: 11px; color: var(--muted); font-weight: 400; margin-top: 2px; }
.crb-docket-no { font-family: 'IBM Plex Mono', monospace; font-weight: 700; font-size: 12px; display: block; }
.crb-revision { font-size: 11px; color: var(--muted); }
.crb-protocol { display: inline-block; background: #173c32; color: #fff; border-radius: 5px; padding: 1px 8px; font-weight: 700; font-family: monospace; font-size: 12px; }
.crb-summary-cell { max-width: 280px; font-size: 12px; line-height: 1.6; color: #344e40; }
.crb-att { display: inline-block; font-size: 11px; background: #eef3ee; border-radius: 4px; padding: 1px 6px; margin: 0 4px 4px 0; }
.crb-att.missing { background: #fdeede; color: #9a5b13; }
.crb-missing { display: block; font-size: 11px; color: #9a5b13; margin-top: 2px; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: #e6ede7; color: #344e40; border: 1px solid var(--border); white-space: nowrap; }
.badge.ok { background: #e3f2e8; color: #1d6b3a; border-color: #bfe0cb; }
.badge.warn { background: #fdeede; color: #9a5b13; border-color: #f0d3ac; }
.crb-verdict-meta { display: block; font-size: 11px; color: var(--muted); margin-top: 3px; }
.crb-return-items { display: block; font-size: 11px; color: #9a5b13; margin-top: 3px; line-height: 1.5; }
.muted { color: var(--muted); font-size: 12px; }
.crb-foot { margin: 10px 0 0; font-size: 12px; color: var(--muted); }
.error-text { color: #b42318; }
</style>
