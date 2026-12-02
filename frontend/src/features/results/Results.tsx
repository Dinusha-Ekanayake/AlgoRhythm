import { ArrowLeft, ChevronDown, GitBranch, Pencil, RotateCcw, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ConsultationApi } from '../consultation/useConsultation'
import type { CandidateResult, ComparisonColumn, ConsultationResult, Question } from '../../types/api'
import { ErrorBanner } from '../../components/ErrorBanner'
import { CandidateCard, OptionRow } from './CandidateCard'
import { ComparisonTable } from './ComparisonTable'
import { ReasoningPanel } from './ReasoningPanel'

interface ResultsProps {
  consultation: ConsultationApi
  categoryTitle: string
}

const HEADLINES: Record<ConsultationResult['status'], string> = {
  recommendation: 'Recommendation',
  only_option: 'Only one option fits',
  tie: 'Two or more equally good options',
  insufficient_evidence: 'No clear winner',
  conditional_only: 'It depends on what you were unsure about',
  no_candidate: 'Nothing fits all your answers',
  conflict: 'Some answers contradict each other',
  unsupported: 'Outside what this system covers',
}

/** Number of comparison columns shown as quick facts on the recommendation. */
const QUICK_FACTS = 3

export function Results({ consultation, categoryTitle }: ResultsProps) {
  const { state, editStep, back, reset } = consultation
  const heading = useRef<HTMLHeadingElement>(null)
  const result = state.response?.result

  useEffect(() => {
    heading.current?.focus()
  }, [result])

  if (!result || !state.response) return null
  const questions = state.response.questions
  const stepOf = (qid: string) => questions.find((q: Question) => q.id === qid)?.step
  const editQuestion = (qid: string) => {
    const step = stepOf(qid)
    if (step) editStep(step)
  }
  const byId = (id: string) => [...result.compatible, ...result.conditional].find((c) => c.id === id)
  const leaders = result.primary.map(byId).filter((c): c is CandidateResult => Boolean(c))
  const facts = result.comparison_columns.slice(0, QUICK_FACTS)
  // Unsupported or contradictory requests have no meaningful candidate list.
  const showCandidates = result.status !== 'unsupported' && result.status !== 'conflict'
  const others = showCandidates ? result.compatible.filter((c) => !result.primary.includes(c.id)) : []
  const conditional = showCandidates && result.status !== 'conditional_only' ? result.conditional : []

  return (
    <section aria-labelledby="result-heading" className="animate-fade-in space-y-8">
      <div>
        <p className="text-sm font-medium text-primary">{categoryTitle}</p>
        <h2 id="result-heading" ref={heading} tabIndex={-1} className="mt-1 text-3xl font-semibold tracking-tight text-ink focus:outline-none">
          {HEADLINES[result.status]}
        </h2>
        {state.notice && (
          <p role="status" className="mt-3 rounded-lg border border-primary/30 bg-primary-tint px-3 py-2 text-sm">
            {state.notice}
          </p>
        )}
        {state.error && (
          <div className="mt-3">
            <ErrorBanner error={state.error} onRetry={consultation.retry} />
          </div>
        )}
      </div>

      <Headline result={result} leaders={leaders} facts={facts} onEdit={editQuestion} />

      {result.general_notes.length > 0 && (
        <ul className="space-y-1 rounded-xl border border-line bg-surface p-4 text-sm text-muted">
          {result.general_notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}

      {(others.length > 0 || conditional.length > 0) && (
        <Section title="Other options">
          <ul className="divide-y divide-line rounded-xl border border-line bg-surface">
            {others.map((c) => (
              <OptionRow
                key={c.id}
                candidate={c}
                reason={(c.cf ?? 0) > 0 ? c.reasons_for[0]?.reason : c.reasons_against[0]?.reason}
              />
            ))}
            {conditional.map((c) => (
              <OptionRow key={c.id} candidate={c} reason={`Only if: ${c.conditions[0]?.reason ?? 'an unsure answer is confirmed'}`} />
            ))}
          </ul>
        </Section>
      )}

      {showCandidates && result.excluded.length > 0 && (
        <Section title="Not suitable">
          <ul className="divide-y divide-line rounded-xl border border-line bg-surface">
            {result.excluded.map((c) => (
              <li key={c.id} className="flex gap-3 px-4 py-3 text-sm">
                <X aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
                <p>
                  <span className="font-medium text-ink">{c.name}</span>
                  <span className="text-muted">: {c.exclusions[0]?.reason}</span>
                </p>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <details className="group rounded-xl border border-line bg-surface">
        <summary className="flex items-center justify-between px-5 py-4 font-semibold text-ink">
          More details
          <ChevronDown aria-hidden className="size-4 transition-transform group-open:rotate-180" />
        </summary>
        <div className="space-y-8 border-t border-line px-5 py-5">
          {showCandidates && (result.compatible.length > 0 || result.conditional.length > 0) && (
            <Section title="Comparison">
              <ComparisonTable candidates={[...result.compatible, ...result.conditional]} columns={result.comparison_columns} />
            </Section>
          )}
          {result.what_would_change.length > 0 && (
            <Section title="What would change the recommendation?">
              <ul className="space-y-2 text-sm">
                {result.what_would_change.map((w, i) => (
                  <li key={`${w.question}-${i}`} className="flex flex-wrap items-baseline gap-x-2 rounded-lg border border-line px-4 py-2">
                    <GitBranch aria-hidden className="size-3.5 self-center text-primary" />
                    <span className="text-ink">
                      If you answered "{w.alternative}" to "{w.prompt}": {w.effect}.
                    </span>
                    <button type="button" className="ml-auto text-primary hover:underline" onClick={() => editQuestion(w.question)}>
                      Change
                    </button>
                  </li>
                ))}
              </ul>
            </Section>
          )}
          <Section title="Your answers">
            <dl className="divide-y divide-line rounded-xl border border-line text-sm">
              {result.answers.map((a) => (
                <div key={a.question} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2">
                  <dt className="flex-1 text-muted">{a.prompt}</dt>
                  <dd className="font-medium text-ink">{a.display}</dd>
                  <button
                    type="button"
                    onClick={() => editStep(a.step)}
                    aria-label={`Edit answer: ${a.prompt}`}
                    className="rounded p-1 text-muted hover:text-primary"
                  >
                    <Pencil aria-hidden className="size-4" />
                  </button>
                </div>
              ))}
            </dl>
          </Section>
          <Section title="Reasoning trace">
            <ReasoningPanel result={result} />
          </Section>
        </div>
      </details>

      <div className="flex flex-wrap gap-3 border-t border-line pt-5">
        <button type="button" onClick={back} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-muted hover:text-ink">
          <ArrowLeft aria-hidden className="size-4" /> Back to questions
        </button>
        <button
          type="button"
          onClick={reset}
          className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-primary-hover"
        >
          <RotateCcw aria-hidden className="size-4" /> New consultation
        </button>
      </div>
    </section>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="text-lg font-semibold text-ink">{title}</h3>
      <div className="mt-3">{children}</div>
    </section>
  )
}

interface HeadlineProps {
  result: ConsultationResult
  leaders: CandidateResult[]
  facts: ComparisonColumn[]
  onEdit: (question: string) => void
}

function Message({ tone, children }: { tone: 'warn' | 'bad' | 'plain'; children: React.ReactNode }) {
  const style = { warn: 'border-warn/30 bg-warn-tint text-ink', bad: 'border-bad/30 bg-bad-tint text-ink', plain: 'border-line bg-surface text-muted' }[tone]
  return <p className={`rounded-xl border p-4 ${style}`}>{children}</p>
}

function Headline({ result, leaders, facts, onEdit }: HeadlineProps) {
  switch (result.status) {
    case 'recommendation':
      return <CandidateCard candidate={leaders[0]} facts={facts} heading={result.sole_compatible ? 'The only option that fits' : 'Recommended'} />
    case 'only_option':
      return (
        <div className="space-y-3">
          <Message tone="warn">This is the only option that meets everything you need, but it is not a good match for your preferences.</Message>
          <CandidateCard candidate={leaders[0]} facts={facts} heading="Only option" />
        </div>
      )
    case 'tie':
      return (
        <div className="grid gap-4 lg:grid-cols-2">
          {leaders.map((c) => (
            <CandidateCard key={c.id} candidate={c} facts={facts} heading="Equally good" />
          ))}
        </div>
      )
    case 'insufficient_evidence':
      return <Message tone="plain">All the options below would work, but your answers do not make one clearly better than the others.</Message>
    case 'conditional_only':
      return (
        <div className="space-y-3">
          <Message tone="warn">Every option depends on something you answered "Not sure" to. Confirm those answers for a firm recommendation.</Message>
          <ul className="divide-y divide-line rounded-xl border border-line bg-surface">
            {result.conditional.map((c) => (
              <OptionRow key={c.id} candidate={c} reason={`Only if: ${c.conditions[0]?.reason ?? 'an unsure answer is confirmed'}`} />
            ))}
          </ul>
        </div>
      )
    case 'no_candidate':
      return <Message tone="bad">No supported algorithm meets all your answers together. See "Not suitable" below, and "More details" for which answer to change.</Message>
    case 'conflict':
      return (
        <div className="space-y-3">
          {result.conflicts.map((c) => (
            <div key={c.rule} className="rounded-xl border border-bad/30 bg-bad-tint p-4">
              <p className="text-ink">{c.reason}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {c.relax.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => onEdit(q)}
                    className="rounded-md border border-line bg-surface px-2.5 py-1 text-sm text-primary hover:border-primary/60"
                  >
                    Change: {result.answers.find((a) => a.question === q)?.prompt ?? q}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )
    case 'unsupported':
      return (
        <div className="space-y-3">
          {result.unsupported.map((u) => (
            <div key={u.rule} className="rounded-xl border border-line bg-surface p-5">
              <p className="text-ink">{u.reason}</p>
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-muted">
                {u.next_steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )
  }
}
