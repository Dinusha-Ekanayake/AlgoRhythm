import { Check } from 'lucide-react'
import { CfBadge } from '../../components/StatusTag'
import type { CandidateResult, ComparisonColumn } from '../../types/api'

interface CandidateCardProps {
  candidate: CandidateResult
  facts: ComparisonColumn[]
  heading?: string
}

/** The recommended algorithm: name, a few reasons and three quick facts. */
export function CandidateCard({ candidate, facts, heading }: CandidateCardProps) {
  const reasons = candidate.reasons_for.slice(0, 3)
  return (
    <article className="rounded-2xl border border-primary/40 bg-surface p-6 shadow-sm ring-1 ring-primary/10">
      {heading && <p className="text-sm font-semibold uppercase tracking-wide text-primary">{heading}</p>}
      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
        <h3 className="text-3xl font-semibold tracking-tight text-ink">{candidate.name}</h3>
        <CfBadge cf={candidate.cf} label={candidate.cf_label} />
      </div>
      <p className="mt-2 text-muted">{candidate.summary}</p>

      {reasons.length > 0 && (
        <ul className="mt-4 space-y-1.5">
          {reasons.map((r) => (
            <li key={r.rule} className="flex gap-2 text-ink">
              <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-ok" />
              {r.reason}
            </li>
          ))}
        </ul>
      )}

      {facts.length > 0 && (
        <dl className="mt-5 grid gap-3 sm:grid-cols-3">
          {facts.map((f) => (
            <div key={f.key} className="rounded-xl bg-page px-4 py-3">
              <dt className="text-xs font-medium uppercase tracking-wide text-muted">{f.label}</dt>
              <dd className="mt-1 font-medium text-ink">{candidate.comparison[f.key] ?? '-'}</dd>
            </div>
          ))}
        </dl>
      )}

      {candidate.pipeline.length > 0 && (
        <div className="mt-5">
          <p className="text-sm font-medium text-ink">Before using it</p>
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

/** One line per algorithm: name, confidence and its main reason. */
export function OptionRow({ candidate, reason }: { candidate: CandidateResult; reason?: string }) {
  return (
    <li className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5 px-4 py-3">
      <span className="font-medium text-ink">{candidate.name}</span>
      {candidate.cf !== null && <span className="text-xs text-muted">Confidence {candidate.cf.toFixed(2)}</span>}
      {reason && <span className="basis-full text-sm text-muted">{reason}</span>}
    </li>
  )
}
