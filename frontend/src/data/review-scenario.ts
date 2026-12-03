/** C-41 场景的前端标准填单内容，与后端 app/review_scenario.py 口径一致。 */
import type { SubmitPayload } from '@/api/review-docket'

export const C41_REVIEWER = '林岚'
export const C41_OWNER = '沈知行'
export const SEED_RESUME_TOKEN = 'c41a-linlan-receipt-9f3a2c7e'
export const SEED_RECEIPT_NO = 'LJ-C41-A-001'

export const SCENARIO_A: SubmitPayload = {
  conclusion_no: 'C-41',
  conclusion_id: 4,
  revision: 'A',
  revision_label: '旧稿 A（首轮送审）',
  submitted_by: C41_OWNER,
  idempotency_key: 'c41-submit-a-first',
  remark: '首次送审：V2 方案 + 附件 A；附件 A-2 平行样复核记录尚有一份在途。',
  summary:
    '原稿摘要 A：C-41 首轮实验依据 FA-C41 V2 方案完成，三组重复观测均值 42.7、组间偏差 6.8%，初步支持结论 C-41 成立；附件 A 为本轮观测与复核材料。',
  protocol: { no: 'FA-C41', version: 'V2', title: 'C-41 药效学验证方案（V2）', approved_at: '2026-11-20' },
  attachments: [
    {
      code: 'A-1',
      name: '附件A-1：C-41 首轮观测数据.csv',
      kind: '数据附件',
      available: true,
      state: '已到件',
      note: '评审员已读到的主数据',
    },
    {
      code: 'A-2',
      name: '附件A-2：平行样复核记录.pdf',
      kind: '数据附件',
      available: false,
      state: '在途',
      note: '尚有一份在途，评审时找不到该件须指出缺 A-2',
    },
  ],
}

export const SCENARIO_B: SubmitPayload = {
  conclusion_no: 'C-41',
  conclusion_id: 4,
  revision: 'B',
  revision_label: '更正版 B（V3 复测）',
  submitted_by: C41_OWNER,
  idempotency_key: 'c41-submit-b-corrected',
  remark: '更正版 B：改用 V3 方案并附附件 B，摘要同步更正。',
  summary:
    '更正版摘要 B：依据 FA-C41 V3 方案复测，C-41 关键指标偏差收敛至 3% 以内，首轮 6.8% 的偏差定位为平行样操作差异，结论 C-41 维持成立，摘要已更正。',
  protocol: { no: 'FA-C41', version: 'V3', title: 'C-41 药效学验证方案（V3 更正版）', approved_at: '2026-12-01' },
  attachments: [
    { code: 'B-1', name: '附件B-1：C-41 更正版复测原始数据集.csv', kind: '数据附件', available: true, state: '已到件', note: '' },
    { code: 'B-2', name: '附件B-2：复测统计分析报告.pdf', kind: '数据附件', available: true, state: '已到件', note: '' },
    { code: 'B-3', name: '附件B-3：更正说明（摘要与方案版本变更）.pdf', kind: '说明文件', available: true, state: '已到件', note: '' },
  ],
}
