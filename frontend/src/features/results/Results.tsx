import { Check, ChevronDown, GitBranch, Lightbulb, ListChecks, Pencil, RotateCcw, Scale, StickyNote, Table2, Workflow, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ConsultationApi } from '../consultation/useConsultation'
import type { CandidateResult, ComparisonColumn, ConsultationResult, Question } from '../../types/api'
import { ErrorBanner } from '../../components/ErrorBanner'
import { CandidateCard, ConfidenceMeter, OptionRow } from './CandidateCard'
import { ComparisonTable } from './ComparisonTable'
import { ConflictSetPanel } from './ConflictSetPanel'
import { ReasoningPanel } from './ReasoningPanel'

interface ResultsProps {
  consultation: ConsultationApi
  categoryTitle: string
}

const HEADLINES: Record<ConsultationResult['status'], string> = {
  recommendation: 'Recommendation',
  only_option: 'Recommendation',
  tie: 'Recommendation',
  insufficient_evidence: 'Recommendation',
  conditional_only: 'Recommendation',
  no_candidate: 'Closest option',
  conflict: 'Some answers contradict each other',
  unsupported: 'Recommendation',
}

/** Number of comparison columns shown as quick facts on the recommendation. */
const QUICK_FACTS = 3

export function Results({ consultation, categoryTitle }: ResultsProps) {
  const { state, editStep, reset } = consultation
  const heading = useRef<HTMLHeadingElement>(null)
  const [showAlternatives, setShowAlternatives] = useState(false)
  const [openDetail, setOpenDetail] = useState<string | null>(null)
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
  const all = [...result.compatible, ...result.conditional, ...result.excluded]
  const best = all.find((c) => c.id === result.best) ?? null
  const facts = result.comparison_columns.slice(0, QUICK_FACTS)
  // Unsupported or contradictory requests have no meaningful candidate list.
  const showCandidates = result.status !== 'unsupported' && result.status !== 'conflict'
  const others = showCandidates ? result.compatible.filter((c) => c.id !== result.best) : []
  const conditional = showCandidates ? result.conditional.filter((c) => c.id !== result.best) : []
  const notSuitable = result.excluded.filter((c) => c.id !== result.best)

  const details: { id: string; label: string; title: string; icon: typeof X; count?: number; content: React.ReactNode }[] = []
  if (showCandidates && (result.compatible.length > 0 || result.conditional.length > 0)) {
    details.push({
      id: 'comparison', label: 'Comparison', title: 'Side-by-side comparison', icon: Table2,
      content: <ComparisonTable candidates={[...result.compatible, ...result.conditional]} columns={result.comparison_columns} />,
    })
  }
  if (showCandidates && notSuitable.length > 0) {
    details.push({
      id: 'excluded', label: 'Not suitable', title: 'Not suitable for your answers', icon: X, count: notSuitable.length,
      content: (
        <ul className="divide-y divide-line rounded-xl border border-line">
          {notSuitable.map((c) => (
            <li key={c.id} className="flex gap-3 px-4 py-3 text-sm">
              <X aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
              <p>
                <span className="font-medium text-ink">{c.name}</span>
                <span className="text-muted">: {c.exclusions[0]?.reason}</span>
              </p>
            </li>
          ))}
        </ul>
      ),
    })
  }
  if (result.what_would_change.length > 0) {
    details.push({
      id: 'whatif', label: 'What would change', title: 'What would change the recommendation?', icon: GitBranch,
      count: result.what_would_change.length,
      content: (
        <ul className="space-y-2 text-sm">
          {result.what_would_change.map((w, i) => (
            <li key={`${w.question}-${i}`} className="flex flex-wrap items-baseline gap-x-2 rounded-lg border border-line px-4 py-2">
              <span className="text-ink">
                If you answered "{w.alternative}" to "{w.prompt}": {w.effect}.
              </span>
              <button type="button" className="ml-auto text-primary hover:underline" onClick={() => editQuestion(w.question)}>
                Change
              </button>
            </li>
          ))}
        </ul>
      ),
    })
  }
  if (showCandidates && result.assumed.length > 0) {
    details.push({
      id: 'assumptions', label: 'Assumptions', title: 'What we assumed', icon: Lightbulb, count: result.assumed.length,
      content: (
        <div className="text-sm">
          <p className="text-muted">To keep the questions short, these were not asked:</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-ink">
            {result.assumed.map((a) => (
              <li key={a.question}>{a.note}</li>
            ))}
          </ul>
        </div>
      ),
    })
  }
  const nextSteps = result.unsupported.filter((u) => u.advice).flatMap((u) => u.next_steps)
  if (nextSteps.length > 0) {
    details.push({
      id: 'steps', label: 'Next steps', title: 'Useful next steps', icon: ListChecks, count: nextSteps.length,
      content: (
        <ul className="list-disc space-y-1 pl-5 text-sm text-ink">
          {nextSteps.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      ),
    })
  }
  if (result.general_notes.length > 0) {
    details.push({
      id: 'notes', label: 'Notes', title: 'Notes and advice', icon: StickyNote, count: result.general_notes.length,
      content: (
        <ul className="list-disc space-y-1 pl-5 text-sm text-ink">
          {result.general_notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      ),
    })
  }
  details.push({
    id: 'answers', label: 'Your answers', title: 'Your answers', icon: ListChecks, count: result.answers.length,
    content: (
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
    ),
  })
  if (result.agenda.some((a) => new Set(a.members.map((m) => m.rule)).size > 1)) {
    details.push({
      id: 'conflict', label: 'Conflict resolution', title: 'Conflict set and conflict resolution', icon: Scale,
      content: <ConflictSetPanel result={result} />,
    })
  }
  details.push({
    id: 'rules', label: 'Rules fired', title: 'Reasoning trace: every rule applied', icon: Workflow, count: result.trace.length,
    content: <ReasoningPanel result={result} />,
  })

  return (
    <section aria-labelledby="result-heading" className="animate-fade-in space-y-8">
      <div>
        <p className="text-sm font-medium text-primary">{categoryTitle}</p>
        <h2 id="result-heading" ref={heading} tabIndex={-1} className="mt-1 text-2xl font-semibold sm:text-3xl tracking-tight text-ink focus:outline-none">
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

      <Headline result={result} best={best} facts={facts} onEdit={editQuestion} />

      {(others.length > 0 || conditional.length > 0) && (
        <section>
          <button
            type="button"
            aria-expanded={showAlternatives}
            aria-controls="alternatives"
            onClick={() => setShowAlternatives((v) => !v)}
            className="inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-4 py-2 text-sm font-semibold text-primary hover:border-primary/60"
          >
            {showAlternatives ? 'Hide' : 'Show'} alternative solutions ({others.length + conditional.length})
            <ChevronDown aria-hidden className={`size-4 transition-transform ${showAlternatives ? 'rotate-180' : ''}`} />
          </button>
          {showAlternatives && (
          <ul id="alternatives" className="mt-3 divide-y divide-line rounded-xl border border-line bg-surface">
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
          )}
        </section>
      )}

      <section aria-label="Details" className="space-y-3">
        <p className="text-sm font-semibold text-ink">Details</p>
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Detail sections">
          {details.map((d) => (
            <button
              key={d.id}
              type="button"
              role="tab"
              aria-selected={openDetail === d.id}
              aria-controls={`detail-${d.id}`}
              onClick={() => setOpenDetail((cur) => (cur === d.id ? null : d.id))}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors ${
                openDetail === d.id ? 'border-primary bg-primary text-on-primary' : 'border-line bg-surface text-ink hover:border-primary/60'
              }`}
            >
              <d.icon aria-hidden className="size-4" />
              {d.label}
              {d.count !== undefined && (
                <span className={`rounded-full px-1.5 text-xs ${openDetail === d.id ? 'bg-on-primary/20' : 'bg-page text-muted'}`}>{d.count}</span>
              )}
            </button>
          ))}
        </div>
        {details
          .filter((d) => d.id === openDetail)
          .map((d) => (
            <div key={d.id} id={`detail-${d.id}`} role="tabpanel" className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
              <h3 className="text-base font-semibold text-ink">{d.title}</h3>
              <div className="mt-3">{d.content}</div>
            </div>
          ))}
      </section>

      <div className="flex flex-wrap gap-3 border-t border-line pt-5">
        <button
          type="button"
          onClick={reset}
          className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-primary-hover"
        >
          <RotateCcw aria-hidden className="size-4" /> Start again
        </button>
      </div>
    </section>
  )
}

interface HeadlineProps {
  result: ConsultationResult
  best: CandidateResult | null
  facts: ComparisonColumn[]
  onEdit: (question: string) => void
}

type Tone = 'warn' | 'bad' | 'plain'

function Message({ tone, children }: { tone: Tone; children: React.ReactNode }) {
  const style = { warn: 'border-warn/30 bg-warn-tint text-ink', bad: 'border-bad/30 bg-bad-tint text-ink', plain: 'border-line bg-surface text-muted' }[tone]
  return <p className={`rounded-xl border p-4 ${style}`}>{children}</p>
}

/** A short line saying how firm the recommendation is, when it needs saying. */
function firmness(result: ConsultationResult, best: CandidateResult): { tone: Tone; text: string } | null {
  const equallyGood = [...result.compatible, ...result.conditional]
    .filter((c) => result.primary.includes(c.id) && c.id !== best.id)
    .map((c) => c.name)
    .join(' and ')
  switch (result.status) {
    case 'tie':
      return { tone: 'plain', text: `${equallyGood} is just as good a choice for your answers.` }
    case 'insufficient_evidence':
      return { tone: 'plain', text: 'Your answers do not separate the options strongly, so this is the dependable everyday choice.' }
    case 'only_option':
      return { tone: 'warn', text: 'This is the only option that meets everything you need, though it is not a great match for your preferences.' }
    case 'conditional_only':
      return { tone: 'warn', text: `This assumes: ${best.conditions[0]?.reason ?? 'an answer you were unsure about'}` }
    case 'no_candidate':
      return { tone: 'bad', text: `Nothing meets every answer. This comes closest, but: ${best.exclusions[0]?.reason ?? 'it breaks one requirement'}` }
    default:
      return null
  }
}

function ConflictView({ result, onEdit }: { result: ConsultationResult; onEdit: (question: string) => void }) {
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
}

/** Named method for requests outside the detailed rules: same layout as a normal recommendation. */
function AdviceView({ result }: { result: ConsultationResult }) {
  const [showAlternative, setShowAlternative] = useState(false)
  const advised = result.unsupported.filter((u) => u.advice)
  const plain = result.unsupported.filter((u) => !u.advice)
  return (
    <div className="space-y-4">
      {advised.map((u) => {
        const advice = u.advice as NonNullable<typeof u.advice>
        return (
          <div key={u.rule} className="space-y-4">
            <article className="rounded-2xl border border-primary/40 bg-surface p-6 shadow-sm ring-1 ring-primary/10">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold uppercase tracking-wide text-primary">Recommended</p>
                  <h3 className="mt-1 text-2xl font-semibold tracking-tight text-ink sm:text-3xl">{advice.name}</h3>
                  <p className="mt-2 text-muted">{advice.why}</p>
                </div>
                <ConfidenceMeter cf={advice.confidence} />
              </div>
              <section className="mt-5" aria-label="Rules fired for this recommendation">
                <p className="text-sm font-semibold text-ink">Why: rules fired</p>
                <ul className="mt-2 space-y-1.5 text-sm">
                  <li className="flex gap-2">
                    <Check aria-label="supports" className="mt-0.5 size-4 shrink-0 text-ok" />
                    <span className="shrink-0 rounded bg-page px-1.5 py-0.5 font-mono text-xs text-muted">{u.rule}</span>
                    <span className="text-ink">{u.reason}</span>
                  </li>
                </ul>
              </section>
              <p className="mt-4 border-t border-line pt-3 text-xs text-muted">
                This is general expert advice: the detailed, ranked rules cover the other cases.
              </p>
            </article>
            <section>
              <button
                type="button"
                aria-expanded={showAlternative}
                onClick={() => setShowAlternative((v) => !v)}
                className="inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-4 py-2 text-sm font-semibold text-primary hover:border-primary/60"
              >
                {showAlternative ? 'Hide' : 'Show'} alternative solutions (1)
                <ChevronDown aria-hidden className={`size-4 transition-transform ${showAlternative ? 'rotate-180' : ''}`} />
              </button>
              {showAlternative && (
                <p className="mt-3 rounded-xl border border-line bg-surface px-4 py-3 text-sm text-ink">{advice.also}</p>
              )}
            </section>
          </div>
        )
      })}
      {plain.map((u) => (
        <div key={u.rule} className="rounded-xl border border-line bg-surface p-5">
          <p className="text-ink">{u.reason}</p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-muted">
            {u.next_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  )
}

function Headline({ result, best, facts, onEdit }: HeadlineProps) {
  if (result.status === 'conflict') return <ConflictView result={result} onEdit={onEdit} />
  if (result.status === 'unsupported') return <AdviceView result={result} />
  if (!best) return <Message tone="bad">No supported algorithm matches these answers.</Message>
  const note = firmness(result, best)
  return (
    <div className="space-y-3">
      <CandidateCard candidate={best} facts={facts} heading={result.status === 'no_candidate' ? 'Closest option' : 'Recommended'} />
      {note && <Message tone={note.tone}>{note.text}</Message>}
    </div>
  )
}
