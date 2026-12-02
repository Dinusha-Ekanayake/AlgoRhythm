import { ArrowLeft, Ban, ChevronDown, GitBranch, Pencil, RotateCcw } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ConsultationApi } from '../consultation/useConsultation'
import type { CandidateResult, ConsultationResult, Question } from '../../types/api'
import { ErrorBanner } from '../../components/ErrorBanner'
import { CandidateCard } from './CandidateCard'
import { ComparisonTable } from './ComparisonTable'
import { ReasoningPanel } from './ReasoningPanel'

interface ResultsProps {
  consultation: ConsultationApi
  categoryTitle: string
}

const HEADLINES: Record<ConsultationResult['status'], string> = {
  recommendation: 'Recommendation',
  only_option: 'Only one candidate meets your requirements',
  tie: 'Several equally plausible options',
  insufficient_evidence: 'Compatible options your answers do not distinguish',
  conditional_only: 'No candidate is confirmed yet',
  no_candidate: 'No candidate satisfies every requirement',
  conflict: 'Your requirements conflict',
  unsupported: 'Outside what this system supports',
}

export function Results({ consultation, categoryTitle }: ResultsProps) {
  const { state, editStep, back, reset } = consultation
  const heading = useRef<HTMLHeadingElement>(null)
  const result = state.response?.result

  useEffect(() => {
    heading.current?.focus()
  }, [result])

  if (!result || !state.response) return null
  const questions = state.response.questions
  const byId = (id: string) => [...result.compatible, ...result.conditional].find((c) => c.id === id)
  const leaders = result.primary.map(byId).filter((c): c is CandidateResult => Boolean(c))
  // Unsupported or contradictory requests have no meaningful candidate list.
  const showCandidates = result.status !== 'unsupported' && result.status !== 'conflict'
  const others = showCandidates ? result.compatible.filter((c) => !result.primary.includes(c.id)) : []
  // Compatible but with net evidence against them: valid, yet not offered as recommended alternatives.
  const alternatives = others.filter((c) => (c.cf ?? 0) > 0)
  const weak = others.filter((c) => (c.cf ?? 0) <= 0)
  const stepOf = (qid: string) => questions.find((q: Question) => q.id === qid)?.step

  return (
    <section aria-labelledby="result-heading" className="animate-fade-in space-y-8">
      <div>
        <p className="text-sm font-medium text-primary">{categoryTitle} · consultation result</p>
        <h2 id="result-heading" ref={heading} tabIndex={-1} className="mt-1 text-3xl font-semibold tracking-tight text-ink">
          {HEADLINES[result.status]}
        </h2>
        {state.notice && (
          <p role="status" className="mt-3 rounded-lg border border-primary/30 bg-primary-tint px-3 py-2 text-sm">
            {state.notice}
          </p>
        )}
        {state.error && <div className="mt-3"><ErrorBanner error={state.error} onRetry={consultation.retry} /></div>}
      </div>

      <Headline result={result} leaders={leaders} onEdit={(q) => { const s = stepOf(q); if (s) editStep(s) }} />

      {result.general_notes.length > 0 && (
        <ul className="space-y-1 rounded-xl border border-line bg-surface p-4 text-sm text-muted">
          {result.general_notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}

      {alternatives.length > 0 && (
        <Section title="Valid alternatives" subtitle="Each meets every requirement you marked as essential, ranked by heuristic support.">
          <div className="grid gap-4 lg:grid-cols-2">
            {alternatives.map((c) => (
              <CandidateCard key={c.id} candidate={c} />
            ))}
          </div>
        </Section>
      )}

      {weak.length > 0 && (
        <Section title="Also compatible, but poorly suited" subtitle="These meet every essential requirement, but your answers count against them.">
          <ul className="divide-y divide-line rounded-xl border border-line bg-surface text-sm">
            {weak.map((c) => (
              <li key={c.id} className="px-4 py-3">
                <p className="flex flex-wrap items-center gap-x-3">
                  <span className="font-medium text-ink">{c.name}</span>
                  <span className="font-mono text-xs text-muted">CF {c.cf?.toFixed(2)} · {c.cf_label}</span>
                </p>
                <ul className="mt-1 text-muted">
                  {c.reasons_against.slice(0, 2).map((r) => (
                    <li key={r.rule}>
                      {r.reason} <span className="font-mono text-xs">{r.rule}</span>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {showCandidates && result.conditional.length > 0 && result.status !== 'conditional_only' && (
        <Section title="Conditional candidates" subtitle="These could fit, but depend on something you were unsure about.">
          <div className="grid gap-4 lg:grid-cols-2">
            {result.conditional.map((c) => (
              <CandidateCard key={c.id} candidate={c} />
            ))}
          </div>
        </Section>
      )}

      {showCandidates && (result.compatible.length > 0 || result.conditional.length > 0) && (
        <Section title="Comparison">
          <ComparisonTable candidates={[...result.compatible, ...result.conditional]} columns={result.comparison_columns} />
        </Section>
      )}

      {showCandidates && result.excluded.length > 0 && (
        <Section title="Why not the others?" subtitle="Excluded because a known requirement is violated. Preferences cannot override these.">
          <ul className="divide-y divide-line rounded-xl border border-line bg-surface">
            {result.excluded.map((c) => (
              <li key={c.id} className="flex gap-3 px-4 py-3 text-sm">
                <Ban aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
                <div>
                  <p className="font-medium text-ink">{c.name}</p>
                  <ul className="text-muted">
                    {c.exclusions.map((e) => (
                      <li key={e.rule}>
                        {e.reason} <span className="font-mono text-xs">{e.rule}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {result.what_would_change.length > 0 && (
        <Section
          title="What would change the recommendation?"
          subtitle="Computed by re-running the inference with one answer changed, not written by hand."
        >
          <ul className="space-y-2 text-sm">
            {result.what_would_change.map((w, i) => (
              <li key={`${w.question}-${i}`} className="flex flex-wrap items-baseline gap-x-2 rounded-lg border border-line bg-surface px-4 py-2">
                <GitBranch aria-hidden className="size-3.5 self-center text-primary" />
                <span className="text-muted">{w.prompt}</span>
                <span className="text-ink">
                  If "{w.alternative}" instead of "{w.current}": {w.effect}.
                </span>
                <button type="button" className="ml-auto text-primary hover:underline" onClick={() => { const s = stepOf(w.question); if (s) editStep(s) }}>
                  Change
                </button>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title="Your answers">
        {result.assumptions.length > 0 && (
          <p className="mb-2 text-sm text-warn">
            You were unsure about {result.assumptions.length} question{result.assumptions.length > 1 ? 's' : ''}. Unknown answers
            are never treated as "no"; affected candidates are marked conditional.
          </p>
        )}
        <dl className="divide-y divide-line rounded-xl border border-line bg-surface text-sm">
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

      <details className="group rounded-xl border border-line bg-surface">
        <summary className="flex items-center justify-between px-5 py-4 font-semibold text-ink">
          Reasoning trace
          <ChevronDown aria-hidden className="size-4 transition-transform group-open:rotate-180" />
        </summary>
        <div className="border-t border-line px-5 py-4">
          <ReasoningPanel result={result} />
        </div>
      </details>

      <div className="flex flex-wrap gap-3 border-t border-line pt-5">
        <button type="button" onClick={back} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-muted hover:text-ink">
          <ArrowLeft aria-hidden className="size-4" /> Back to questions
        </button>
        <button
          type="button"
          onClick={reset}
          className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium text-ink hover:border-primary/60"
        >
          <RotateCcw aria-hidden className="size-4" /> New consultation
        </button>
      </div>
    </section>
  )
}

function Section({ title, subtitle, children }: { title: string; subtitle?: string; children: React.ReactNode }) {
  return (
    <section>
      <h3 className="text-lg font-semibold text-ink">{title}</h3>
      {subtitle && <p className="mb-3 text-sm text-muted">{subtitle}</p>}
      <div className={subtitle ? '' : 'mt-3'}>{children}</div>
    </section>
  )
}

function Headline({ result, leaders, onEdit }: { result: ConsultationResult; leaders: CandidateResult[]; onEdit: (q: string) => void }) {
  switch (result.status) {
    case 'recommendation':
      return (
        <CandidateCard
          candidate={leaders[0]}
          prominent
          heading={result.sole_compatible ? 'Only compatible option' : 'Recommended'}
        />
      )
    case 'only_option':
      return (
        <div className="space-y-3">
          <p className="rounded-xl border border-warn/30 bg-warn-tint p-4 text-ink">
            This is the only algorithm that satisfies every essential requirement, but your answers count against it. Treat it
            as a fallback, and check whether a requirement could be relaxed (see "What would change").
          </p>
          <CandidateCard candidate={leaders[0]} prominent heading="Only compatible option" />
        </div>
      )
    case 'tie':
      return (
        <div className="space-y-3">
          <p className="text-muted">
            Your answers support these equally well (support within 0.05). Choose by the trade-offs below, or answer differently to
            separate them.
          </p>
          <div className="grid gap-4 lg:grid-cols-2">
            {leaders.map((c) => (
              <CandidateCard key={c.id} candidate={c} prominent />
            ))}
          </div>
        </div>
      )
    case 'insufficient_evidence':
      return (
        <p className="rounded-xl border border-line bg-surface p-4 text-muted">
          Every option below meets your essential requirements, but none is clearly better on the evidence given. AlgoRhythm will not
          force a winner; the alternatives and comparison show their trade-offs.
        </p>
      )
    case 'conditional_only':
      return (
        <div className="space-y-3">
          <p className="rounded-xl border border-warn/30 bg-warn-tint p-4 text-ink">
            Every remaining candidate depends on something you were unsure about. Confirm those answers to get a firm
            recommendation, or use the conditional advice below.
          </p>
          <div className="grid gap-4 lg:grid-cols-2">
            {result.conditional.map((c) => (
              <CandidateCard key={c.id} candidate={c} />
            ))}
          </div>
        </div>
      )
    case 'no_candidate':
      return (
        <p className="rounded-xl border border-bad/30 bg-bad-tint p-4 text-ink">
          None of the supported algorithms satisfies every requirement together. See "Why not the others?" and "What would change"
          for the requirements you could reconsider. AlgoRhythm never relaxes a requirement silently.
        </p>
      )
    case 'conflict':
      return (
        <div className="space-y-3">
          {result.conflicts.map((c) => (
            <div key={c.rule} className="rounded-xl border border-bad/30 bg-bad-tint p-4">
              <p className="text-ink">{c.reason}</p>
              <p className="mt-2 text-sm text-muted">Reconsider one of these answers:</p>
              <div className="mt-1 flex flex-wrap gap-2">
                {c.relax.map((q) => (
                  <button key={q} type="button" onClick={() => onEdit(q)} className="rounded-md border border-line bg-surface px-2.5 py-1 text-sm text-primary hover:border-primary/60">
                    Edit {q.replace(/_/g, ' ')}
                  </button>
                ))}
              </div>
              <p className="mt-2 font-mono text-xs text-muted">{c.rule}</p>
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
              <p className="mt-3 text-sm font-medium text-ink">Useful next steps</p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-muted">
                {u.next_steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
              <p className="mt-2 font-mono text-xs text-muted">{u.rule}</p>
            </div>
          ))}
        </div>
      )
  }
}
