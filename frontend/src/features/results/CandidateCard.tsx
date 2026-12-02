import { Check, Minus } from 'lucide-react'
import type { CandidateResult, ComparisonColumn } from '../../types/api'
import { confidenceWord } from './confidence'
import { formatBound } from './formatBound'

interface CandidateCardProps {
  candidate: CandidateResult
  facts: ComparisonColumn[]
  heading?: string
  /** How many rules the system applied in this consultation. */
  totalRules?: number
}

/** Rule ids shown on the card before "and N more". */
const MAX_RULES = 6

function ConfidenceMeter({ cf }: { cf: number | null }) {
  const pct = Math.round(Math.max(cf ?? 0, 0) * 100)
  return (
    <div className="w-full sm:w-48 sm:shrink-0">
      <p className="text-xs font-medium uppercase tracking-wide text-muted">Confidence</p>
      <p className="mt-0.5 font-semibold text-ink">
        {confidenceWord(cf)} <span className="font-mono text-sm text-muted">{cf === null ? '' : cf.toFixed(2)}</span>
      </p>
      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-page" aria-hidden>
        <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

/** The recommended algorithm: name, short explanation, confidence, quick facts and the rules behind it. */
export function CandidateCard({ candidate, facts, heading, totalRules }: CandidateCardProps) {
  const fired = [
    ...candidate.reasons_for.map((r) => ({ rule: r.rule, text: r.reason, positive: true })),
    ...candidate.reasons_against.map((r) => ({ rule: r.rule, text: r.reason, positive: false })),
  ]
  const shown = fired.slice(0, MAX_RULES)
  return (
    <article className="rounded-2xl border border-primary/40 bg-surface p-6 shadow-sm ring-1 ring-primary/10">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1">
          {heading && <p className="text-sm font-semibold uppercase tracking-wide text-primary">{heading}</p>}
          <h3 className="mt-1 text-3xl font-semibold tracking-tight text-ink">{candidate.name}</h3>
          <p className="mt-2 text-muted">{candidate.summary}</p>
        </div>
        <ConfidenceMeter cf={candidate.cf} />
      </div>

      {facts.length > 0 && (
        <dl className="mt-5 grid gap-3 sm:grid-cols-3">
          {facts.map((f) => (
            <div key={f.key} className="rounded-xl bg-page px-4 py-3">
              <dt className="text-xs font-medium uppercase tracking-wide text-muted">{f.label}</dt>
              <dd className="mt-1 font-medium text-ink">{formatBound(candidate.comparison[f.key])}</dd>
            </div>
          ))}
        </dl>
      )}

      {shown.length > 0 && (
        <section className="mt-5" aria-label="Rules fired for this recommendation">
          <p className="text-sm font-semibold text-ink">Why: rules fired</p>
          <ul className="mt-2 space-y-1.5 text-sm">
            {shown.map((r) => (
              <li key={r.rule} className="flex gap-2">
                {r.positive ? (
                  <Check aria-label="supports" className="mt-0.5 size-4 shrink-0 text-ok" />
                ) : (
                  <Minus aria-label="counts against" className="mt-0.5 size-4 shrink-0 text-warn" />
                )}
                <span className="shrink-0 rounded bg-page px-1.5 py-0.5 font-mono text-xs text-muted">{r.rule}</span>
                <span className="text-ink">{r.text}</span>
              </li>
            ))}
          </ul>
          {(fired.length > MAX_RULES || totalRules) && (
            <p className="mt-2 text-xs text-muted">
              {fired.length > MAX_RULES ? `and ${fired.length - MAX_RULES} more. ` : ''}
              {totalRules ? `${totalRules} rules were applied in total (see More details).` : ''}
            </p>
          )}
        </section>
      )}

      {candidate.pipeline.length > 0 && (
        <div className="mt-5">
          <p className="text-sm font-semibold text-ink">Before using it</p>
          <ol className="mt-1 list-decimal space-y-0.5 pl-5 text-sm text-muted">
            {candidate.pipeline.map((p) => (
              <li key={p.step}>{p.step}</li>
            ))}
          </ol>
        </div>
      )}
    </article>
  )
}

/** One line per alternative: name, confidence and its main reason. */
export function OptionRow({ candidate, reason }: { candidate: CandidateResult; reason?: string }) {
  return (
    <li className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5 px-4 py-3">
      <span className="font-medium text-ink">{candidate.name}</span>
      {candidate.cf !== null && (
        <span className="text-xs text-muted">
          Confidence: {confidenceWord(candidate.cf)} ({candidate.cf.toFixed(2)})
        </span>
      )}
      {reason && <span className="basis-full text-sm text-muted">{reason}</span>}
    </li>
  )
}
