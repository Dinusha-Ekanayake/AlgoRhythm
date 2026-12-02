import { Check } from 'lucide-react'
import type { CandidateResult, ComparisonColumn, ComplexitySummary } from '../../types/api'
import { confidenceWord } from './confidence'
import { formatBound } from './formatBound'

interface CandidateCardProps {
  candidate: CandidateResult
  facts: ComparisonColumn[]
  heading?: string
}

/** Rule ids shown on the card before "and N more". */
const MAX_RULES = 5

export function ConfidenceMeter({ cf }: { cf: number | null }) {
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
export function CandidateCard({ candidate, facts, heading }: CandidateCardProps) {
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
          <h3 className="mt-1 text-2xl font-semibold sm:text-3xl tracking-tight text-ink">{candidate.name}</h3>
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

      <ComplexityLine summary={candidate.complexity_summary} />

      <WhyBox name={candidate.name} reasons={candidate.reasons_for.slice(0, 3).map((r) => r.reason)} goodToKnow={candidate.tradeoff} />

      {fired.length > 0 && (
        <p className="mt-4 flex flex-wrap items-center gap-1.5 text-xs text-muted" aria-label="Rules fired for this recommendation">
          <span className="font-semibold text-ink">Rules fired:</span>
          {shown.map((r) => (
            <span key={r.rule} className={`rounded px-1.5 py-0.5 font-mono ${r.positive ? 'bg-ok-tint text-ok' : 'bg-warn-tint text-warn'}`}>
              {r.rule}
            </span>
          ))}
          {fired.length > shown.length && <span>and {fired.length - shown.length} more (see Details)</span>}
        </p>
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

/** Plain-language summary of why this option was chosen, and the main thing to keep in mind. */
export function WhyBox({ name, reasons, goodToKnow }: { name: string; reasons: string[]; goodToKnow?: string }) {
  if (reasons.length === 0 && !goodToKnow) return null
  return (
    <section className="mt-5 rounded-xl bg-primary-tint p-4" aria-labelledby="why-heading">
      <h4 id="why-heading" className="text-sm font-semibold text-primary">
        Why this recommendation
      </h4>
      {reasons.length > 0 && (
        <>
          {(reasons.length > 1 || goodToKnow) && <p className="mt-1 text-sm text-ink">{name} best fits your answers because:</p>}
          <ul className="mt-1.5 space-y-1 text-sm text-ink">
            {reasons.map((r) => (
              <li key={r} className="flex gap-2">
                <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-ok" />
                {r}
              </li>
            ))}
          </ul>
        </>
      )}
      {goodToKnow && (
        <p className="mt-2 text-sm text-ink">
          <span className="font-semibold">Good to know: </span>
          {goodToKnow}
        </p>
      )}
    </section>
  )
}

/** One compact line of time and space complexity, with a key to the letters. */
export function ComplexityLine({ summary }: { summary: ComplexitySummary | undefined }) {
  if (!summary || !('kind' in summary)) return null
  const parts: [string, string][] =
    summary.kind === 'cases'
      ? [['Best', summary.best], ['Average', summary.average], ['Worst', summary.worst]]
      : [['Training', summary.training], ['Prediction', summary.prediction]]
  return (
    <div className="mt-3 rounded-xl border border-line px-4 py-3 text-sm" aria-label="Time and space complexity">
      <p className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <span className="font-semibold text-ink">{summary.kind === 'cases' ? 'Time' : 'Cost'}</span>
        {parts.map(([label, value]) => (
          <span key={label} className="text-muted">
            {label} <span className="font-semibold text-ink">{formatBound(value)}</span>
          </span>
        ))}
        <span className="text-muted">
          <span className="font-semibold text-ink">Space</span> <span className="font-semibold text-ink">{formatBound(summary.space)}</span>
        </span>
      </p>
      <p className="mt-1 text-xs text-muted">{summary.key}</p>
    </div>
  )
}
