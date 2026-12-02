import { ArrowLeft, ArrowRight, Loader2 } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ConsultationApi } from './useConsultation'
import { QuestionField } from './QuestionField'
import { ErrorBanner } from '../../components/ErrorBanner'

interface ConsultationStepProps {
  consultation: ConsultationApi
  categoryTitle: string
}

export function ConsultationStep({ consultation, categoryTitle }: ConsultationStepProps) {
  const { state, setAnswer, next, back } = consultation
  const heading = useRef<HTMLHeadingElement>(null)
  const response = state.response

  useEffect(() => {
    heading.current?.focus()
  }, [state.step])

  if (!response) {
    return state.error ? <ErrorBanner error={state.error} onRetry={consultation.retry} /> : <Loading />
  }

  const step = response.steps.find((s) => s.id === state.step)
  const questions = response.questions.filter((q) => q.step === state.step)
  const unanswered = questions.filter((q) => state.answers[q.id] === undefined)
  const issues = new Map(state.error?.issues.map((i) => [i.question, i.message]))
  const visitedSteps = response.steps.filter((s) => response.questions.some((q) => q.step === s.id))
  const isFirstStep = state.history.length === 0

  return (
    <section aria-labelledby="step-heading" className="animate-fade-in">
      {visitedSteps.length > 1 && (
        <nav aria-label="Consultation progress" className="mb-6">
          <ol className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            {visitedSteps.map((s) => (
              <li
                key={s.id}
                aria-current={s.id === state.step ? 'step' : undefined}
                className={s.id === state.step ? 'font-semibold text-primary' : 'text-muted'}
              >
                {s.title}
              </li>
            ))}
          </ol>
        </nav>
      )}

      <p className="text-sm font-medium text-primary">{categoryTitle}</p>
      <h2 id="step-heading" ref={heading} tabIndex={-1} className="mt-1 focus:outline-none text-2xl font-semibold tracking-tight text-ink">
        {step?.title ?? 'Questions'}
      </h2>
      {step?.description && <p className="mt-1 text-muted">{step.description}</p>}

      {state.notice && (
        <p role="status" className="mt-4 rounded-lg border border-primary/30 bg-primary-tint px-3 py-2 text-sm text-ink">
          {state.notice}
        </p>
      )}

      <form
        className="mt-6 space-y-5"
        onSubmit={(e) => {
          e.preventDefault()
          if (unanswered.length === 0 && !state.loading) next()
        }}
      >
        {questions.map((q, i) => (
          <QuestionField
            key={`${q.id}-${state.step}`}
            number={i + 1}
            question={q}
            value={state.answers[q.id]}
            error={issues.get(q.id)}
            onChange={(v) => setAnswer(q.id, v)}
          />
        ))}

        {state.error && <ErrorBanner error={state.error} onRetry={consultation.retry} />}

        <div className="flex items-center justify-between gap-3 border-t border-line pt-5">
          <button
            type="button"
            onClick={isFirstStep ? consultation.reset : back}
            disabled={state.loading}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-muted hover:text-ink disabled:opacity-50"
          >
            <ArrowLeft aria-hidden className="size-4" /> {isFirstStep ? 'All categories' : 'Back'}
          </button>
          <div className="flex items-center gap-3">
            {unanswered.length > 0 && (
              <span className="text-sm text-muted" aria-live="polite">
                {unanswered.length} left to answer
              </span>
            )}
            <button
              type="submit"
              disabled={unanswered.length > 0 || state.loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              {state.loading ? <Loader2 aria-hidden className="size-4 animate-spin" /> : null}
              Next <ArrowRight aria-hidden className="size-4" />
            </button>
          </div>
        </div>
      </form>
    </section>
  )
}

function Loading() {
  return (
    <p role="status" className="flex items-center gap-2 text-muted">
      <Loader2 aria-hidden className="size-4 animate-spin" /> Preparing the consultation...
    </p>
  )
}
