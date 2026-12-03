/** 结论审阅联接口封装：送审快照、领件回执、断线恢复、评审结论与补件。 */
import { request } from './client'

export type AttachmentItem = {
  code: string
  name: string
  kind?: string
  available: boolean
  state: string
  note?: string
}

export type ProtocolSnapshot = {
  no: string
  version: string
  title: string
  approved_at?: string
}

export type DocketSnapshot = {
  conclusion_no: string
  summary: string
  protocol: ProtocolSnapshot
  attachments: AttachmentItem[]
}

export type MissingMaterial = {
  code: string
  name: string
  state: string
  reason: string
}

export type ReviewClaim = {
  id: number
  receipt_no: string
  token: string
  claim_key?: string | null
  reviewer: string
  reviewer_role?: string
  claimed_at: string
  status: string
  read_codes: string[]
  read_log?: { code: string; name: string; at: string }[]
  opinion: string
  result: string | null
  return_items: string[]
  reviewed_at: string | null
  docket_id?: number
  docket_no?: string
  conclusion_no?: string
  revision?: string
}

export type DocketEvent = {
  id: number
  at: string
  type: string
  actor: string
  detail: Record<string, unknown>
}

export type LatestVerdict = {
  claim_id: number
  receipt_no: string
  reviewer: string
  result: string
  opinion: string
  return_items: string[]
  at: string
}

export type Docket = {
  id: number
  docket_no: string
  conclusion_no: string
  conclusion_id?: number | null
  revision: string
  revision_label?: string
  draft_fingerprint?: string
  idempotency_key?: string | null
  status: string
  submitted_by: string
  submitted_at: string
  remark?: string
  snapshot: DocketSnapshot
  claims: ReviewClaim[]
  events: DocketEvent[]
  latest_verdict: LatestVerdict | null
  missing_attachments: MissingMaterial[]
}

export type DocketSummary = Omit<Docket, 'claims' | 'events'> & {
  claims?: Pick<ReviewClaim, 'id' | 'receipt_no' | 'token' | 'reviewer' | 'status' | 'claimed_at' | 'result' | 'read_codes'>[]
}

export type DraftBoard = {
  docket_id: number
  docket_no: string
  revision: string
  revision_label: string
  status: string
  submitted_by: string
  submitted_at: string
  remark: string
  snapshot: DocketSnapshot
  missing_attachments: MissingMaterial[]
  latest_claim: ReviewClaim | null
  latest_verdict: LatestVerdict | null
}

export type ConclusionBoard = {
  conclusion_no: string
  conclusion_id?: number | null
  owner: string
  case_status: string
  case_summary: string
  case_attachments: AttachmentItem[]
  supplements: { code: string; name: string; by: string; at: string; note: string }[]
  drafts: DraftBoard[]
}

export type ReviewBoard = {
  summary: {
    dockets: number
    pending_claim: number
    in_review: number
    returned: number
    approved: number
    claims: number
    missing_materials: number
  }
  dockets: DocketSummary[]
  claims: ReviewClaim[]
  conclusions: ConclusionBoard[]
  events: DocketEvent & { docket_id: number; docket_no: string; conclusion_no: string; revision: string }[]
}

export type SubmitPayload = {
  conclusion_no: string
  summary: string
  revision?: string
  revision_label?: string
  submitted_by?: string
  remark?: string
  conclusion_id?: number | null
  idempotency_key?: string
  protocol?: Partial<ProtocolSnapshot>
  protocol_no?: string
  protocol_version?: string
  protocol_title?: string
  attachments: Array<string | Partial<AttachmentItem>>
}

async function parse<T>(response: Response): Promise<T> {
  let data: unknown = null
  try {
    data = await response.json()
  } catch {
    throw new Error(`接口返回 ${response.status}，响应无法解析`)
  }
  if (!response.ok) {
    const detail = (data as { detail?: string; message?: string })?.detail
      ?? (data as { message?: string })?.message
      ?? `接口返回 ${response.status}`
    throw new Error(detail)
  }
  return data as T
}

export async function getReviewBoard(): Promise<ReviewBoard> {
  return parse<ReviewBoard>(await request('/api/conclusion-review/board'))
}

export async function listDockets(params: Record<string, string | number> = {}): Promise<{
  items: DocketSummary[]
  total: number
  page: number
  size: number
}> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '' && value !== null) query.set(key, String(value))
  }
  const qs = query.toString()
  return parse(await request(`/api/conclusion-review/dockets${qs ? `?${qs}` : ''}`))
}

export async function submitDocket(payload: SubmitPayload): Promise<{
  ok: boolean
  message: string
  duplicated: boolean
  docket: Docket
}> {
  return parse(await request('/api/conclusion-review/submissions', {
    method: 'POST',
    body: JSON.stringify(payload),
  }))
}

export async function getDocket(id: number): Promise<Docket> {
  return parse<Docket>(await request(`/api/conclusion-review/dockets/${id}`))
}

export async function claimDocket(
  id: number,
  body: { reviewer: string; reviewer_role?: string; claim_key?: string },
): Promise<{ ok: boolean; message: string; receipt: ReviewClaim; docket: Docket }> {
  return parse(await request(`/api/conclusion-review/dockets/${id}/claims`, {
    method: 'POST',
    body: JSON.stringify(body),
  }))
}

export async function listClaims(params: Record<string, string> = {}): Promise<{ items: ReviewClaim[]; total: number }> {
  const query = new URLSearchParams(params)
  const qs = query.toString()
  return parse(await request(`/api/conclusion-review/claims${qs ? `?${qs}` : ''}`))
}

export async function claimByToken(token: string): Promise<{ ok: boolean; receipt: ReviewClaim; docket: Docket }> {
  return parse(await request(`/api/conclusion-review/claims/by-token/${encodeURIComponent(token)}`))
}

export async function saveProgress(
  docketId: number,
  claimId: number,
  body: { read_codes?: string[]; attachment_code?: string; note?: string },
): Promise<{ ok: boolean; message: string; receipt: ReviewClaim }> {
  return parse(await request(`/api/conclusion-review/dockets/${docketId}/claims/${claimId}/progress`, {
    method: 'POST',
    body: JSON.stringify(body),
  }))
}

export async function submitVerdict(
  docketId: number,
  claimId: number,
  body: { result: string; opinion?: string; return_items?: string[] },
): Promise<{ ok: boolean; message: string; receipt: ReviewClaim; docket: Docket }> {
  return parse(await request(`/api/conclusion-review/dockets/${docketId}/claims/${claimId}/verdict`, {
    method: 'POST',
    body: JSON.stringify(body),
  }))
}

export async function supplementAttachment(
  conclusionNo: string,
  body: { name: string; code?: string; kind?: string; by?: string; note?: string; target_docket_id?: number },
): Promise<{ ok: boolean; message: string; supplement: unknown }> {
  return parse(await request(`/api/conclusion-review/conclusions/${encodeURIComponent(conclusionNo)}/supplements`, {
    method: 'POST',
    body: JSON.stringify(body),
  }))
}

export async function resetC41(): Promise<{ ok: boolean; message: string; board: ReviewBoard }> {
  return parse(await request('/api/conclusion-review/demo/reset-c41', { method: 'POST' }))
}
