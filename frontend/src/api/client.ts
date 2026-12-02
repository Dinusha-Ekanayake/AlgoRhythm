import type { Answers, Category, CategoryId, EvaluateResponse, KnowledgeOverview, UserRuleIn } from '../types/api'

export class ApiError extends Error {
  readonly status: number
  readonly issues: { question: string; message: string }[]

  constructor(message: string, status: number, issues: { question: string; message: string }[] = []) {
    super(message)
    this.status = status
    this.issues = issues
  }
}

const BASE = import.meta.env.VITE_API_BASE ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    })
  } catch {
    throw new ApiError('Could not reach the AlgoRhythm server. Check that the backend is running.', 0)
  }
  if (!response.ok) {
    let issues: { question: string; message: string }[] = []
    let detail = ''
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
      if (Array.isArray(body.detail)) {
        issues = body.detail.map((d: { question?: string; loc?: unknown[]; message?: string; msg?: string }) => ({
          question: d.question ?? String(d.loc?.at(-1) ?? ''),
          message: d.message ?? d.msg ?? 'Invalid value',
        }))
      }
    } catch {
      // Non-JSON error body: fall through to the generic message.
    }
    const message =
      detail || (response.status === 422 ? 'Some answers were not accepted.' : `The server returned an error (${response.status}).`)
    throw new ApiError(message, response.status, issues)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export const api = {
  categories: () => request<Category[]>('/api/categories'),
  knowledge: () => request<KnowledgeOverview>('/api/knowledge'),
  evaluate: (category: CategoryId, answers: Answers) =>
    request<EvaluateResponse>('/api/recommendations/evaluate', {
      method: 'POST',
      body: JSON.stringify({ category, answers }),
    }),
  addRule: (category: CategoryId, rule: UserRuleIn) =>
    request<{ id: string }>(`/api/knowledge/${category}/rules`, { method: 'POST', body: JSON.stringify(rule) }),
  deleteRule: (category: CategoryId, ruleId: string) =>
    request<void>(`/api/knowledge/${category}/rules/${encodeURIComponent(ruleId)}`, { method: 'DELETE' }),
  setRuleEnabled: (category: CategoryId, ruleId: string, enabled: boolean) =>
    request<{ enabled: boolean }>(`/api/knowledge/${category}/rules/${encodeURIComponent(ruleId)}/enabled`, {
      method: 'PUT',
      body: JSON.stringify({ enabled }),
    }),
}
