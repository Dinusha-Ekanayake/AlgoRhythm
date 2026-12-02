import { useCallback, useEffect, useRef, useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { Answers, AnswerValue, CategoryId, EvaluateResponse } from '../../types/api'

/**
 * Consultation state. The backend owns all reasoning and decides which
 * questions are relevant; this hook only collects answers, tracks the step
 * the user is on, and keeps the latest response.
 */

const STORAGE_KEY = 'algorhythm.consultation.v1'

export type Phase = 'questions' | 'results'

interface Persisted {
  category: CategoryId
  answers: Answers
  step: string | null
  history: string[]
  phase: Phase
}

export interface ConsultationState {
  category: CategoryId | null
  answers: Answers
  response: EvaluateResponse | null
  step: string | null
  history: string[]
  phase: Phase
  loading: boolean
  error: ApiError | null
  notice: string | null
}

const EMPTY: ConsultationState = {
  category: null,
  answers: {},
  response: null,
  step: null,
  history: [],
  phase: 'questions',
  loading: false,
  error: null,
  notice: null,
}

function firstPendingStep(response: EvaluateResponse): string | null {
  const pending = response.questions.find((q) => response.pending.includes(q.id))
  return pending ? pending.step : null
}

function withoutKeys(answers: Answers, keys: string[]): Answers {
  return Object.fromEntries(Object.entries(answers).filter(([k]) => !keys.includes(k)))
}

function loadPersisted(): Persisted | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as Persisted) : null
  } catch {
    return null
  }
}

function primaryNames(response: EvaluateResponse | null): string {
  const result = response?.result
  if (!result || result.primary.length === 0) return ''
  const all = [...result.compatible, ...result.conditional]
  return result.primary.map((id) => all.find((c) => c.id === id)?.name ?? id).join(', ')
}

export function useConsultation() {
  // Restore an unfinished consultation from this browser session.
  const [state, setState] = useState<ConsultationState>(() => {
    const saved = loadPersisted()
    return saved ? { ...EMPTY, ...saved, loading: true } : EMPTY
  })
  const requestId = useRef(0)
  const lastRequest = useRef<{ category: CategoryId; answers: Answers; advanceFrom: string | null } | null>(null)

  const submit = useCallback(
    async (category: CategoryId, answers: Answers, advanceFrom: string | null, markPending = true) => {
    const id = ++requestId.current
    lastRequest.current = { category, answers, advanceFrom }
    // A restored session already starts in the loading state, so it skips this update.
    if (markPending) setState((s) => ({ ...s, category, answers, loading: true, error: null }))
    try {
      const response = await api.evaluate(category, answers)
      if (id !== requestId.current) return // a newer request superseded this one
      setState((s) => {
        const cleaned = withoutKeys(answers, response.ignored_answers)
        const previousPrimary = primaryNames(s.response)
        if (response.complete) {
          const nowPrimary = primaryNames(response)
          const changed = s.phase === 'results' || (previousPrimary !== '' && s.response?.complete)
          return {
            ...s,
            answers: cleaned,
            response,
            phase: 'results',
            step: null,
            history: advanceFrom ? [...s.history, advanceFrom] : s.history,
            loading: false,
            notice:
              changed && previousPrimary && previousPrimary !== nowPrimary
                ? `Your change updated the outcome (previously: ${previousPrimary}).`
                : null,
          }
        }
        const next = firstPendingStep(response)
        const sameStep = next === s.step
        return {
          ...s,
          answers: cleaned,
          response,
          phase: 'questions',
          step: next,
          history: advanceFrom && !sameStep ? [...s.history, advanceFrom] : s.history,
          loading: false,
          notice: sameStep && advanceFrom ? 'A follow-up question was added to this step.' : null,
        }
      })
    } catch (err) {
      if (id !== requestId.current) return
      const error = err instanceof ApiError ? err : new ApiError('Unexpected error.', 0)
      setState((s) => ({ ...s, loading: false, error }))
    }
  },
    [],
  )

  // Re-evaluate a restored consultation once, so its questions and result are current.
  const restored = useRef(state.category !== null)
  useEffect(() => {
    if (!restored.current) return
    restored.current = false
    const saved = loadPersisted()
    // Synchronises with the backend (an external system); state updates happen after the response.
    // oxlint-disable-next-line react/set-state-in-effect
    if (saved) void submit(saved.category, saved.answers, null, false)
  }, [submit])

  useEffect(() => {
    if (!state.category) {
      sessionStorage.removeItem(STORAGE_KEY)
      return
    }
    const persisted: Persisted = {
      category: state.category,
      answers: state.answers,
      step: state.step,
      history: state.history,
      phase: state.phase,
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(persisted))
  }, [state.category, state.answers, state.step, state.history, state.phase])

  const start = useCallback(
    (category: CategoryId, preset?: Answers) => {
      // Changing category clears every answer from the previous consultation.
      setState({ ...EMPTY, category })
      void submit(category, preset ?? {}, null)
    },
    [submit],
  )

  const setAnswer = useCallback((questionId: string, value: AnswerValue | null) => {
    setState((s) => {
      const answers = value === null ? withoutKeys(s.answers, [questionId]) : { ...s.answers, [questionId]: value }
      return { ...s, answers, notice: null }
    })
  }, [])

  const next = useCallback(() => {
    if (!state.category) return
    void submit(state.category, state.answers, state.step)
  }, [state.category, state.answers, state.step, submit])

  const back = useCallback(() => {
    setState((s) => {
      if (s.phase === 'results') {
        const last = s.history.at(-1) ?? null
        return { ...s, phase: 'questions', step: last, history: s.history.slice(0, -1), notice: null }
      }
      if (s.history.length === 0) return s
      return { ...s, step: s.history.at(-1) ?? null, history: s.history.slice(0, -1), notice: null }
    })
  }, [])

  const editStep = useCallback((stepId: string) => {
    setState((s) => {
      const order = s.response?.steps.map((st) => st.id) ?? []
      const asked = new Set(s.response?.questions.map((q) => q.step))
      const target = order.indexOf(stepId)
      const history = order.filter((id, i) => i < target && asked.has(id))
      return { ...s, phase: 'questions', step: stepId, history, notice: null }
    })
  }, [])

  const retry = useCallback(() => {
    const last = lastRequest.current
    if (last) void submit(last.category, last.answers, last.advanceFrom)
  }, [submit])

  const reset = useCallback(() => {
    requestId.current++
    setState(EMPTY)
  }, [])

  return { state, start, setAnswer, next, back, editStep, retry, reset }
}

export type ConsultationApi = ReturnType<typeof useConsultation>
