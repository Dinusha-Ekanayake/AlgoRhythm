import type { Answers, Category, CategoryId, EvaluateResponse, KnowledgeOverview, Scenario } from '../types/api'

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
    try {
      const body = await response.json()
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
      response.status === 422 ? 'Some answers were not accepted.' : `The server returned an error (${response.status}).`
    throw new ApiError(message, response.status, issues)
  }
  return (await response.json()) as T
}

export const api = {
  categories: () => request<Category[]>('/api/categories'),
  scenarios: () => request<Scenario[]>('/api/scenarios'),
  knowledge: () => request<KnowledgeOverview>('/api/knowledge'),
  evaluate: (category: CategoryId, answers: Answers) =>
    request<EvaluateResponse>('/api/consultations/evaluate', {
      method: 'POST',
      body: JSON.stringify({ category, answers }),
    }),
}
