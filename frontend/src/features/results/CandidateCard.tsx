import { CfBadge, StatusTag } from '../../components/StatusTag'
import type { CandidateResult } from '../../types/api'

interface CandidateCardProps {
  candidate: CandidateResult
  prominent?: boolean
  heading?: string
}

/** One candidate: why it fits, what it depends on, and its main trade-off. */
export function CandidateCard({ candidate, prominent = false, heading }: CandidateCardProps) {
  const reasons = candidate.reasons_for.slice(0, prominent ? 4 : 2)
  const against = candidate.reasons_against.slice(0, prominent ? 3 : 1)
  const Title = prominent ? 'h3' : 'h4'
  return (
    <article
      className={`rounded-2xl border bg-surface ${
        prominent ? 'border-primary/40 p-6 shadow-sm ring-1 ring-primary/10' : 'border-line p-5'
      }`}
    >
      {heading && <p className="text-sm font-semibold uppercase tracking-wide text-primary">{heading}</p>}
      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
        <Title className={`${prominent ? 'text-2xl' : 'text-lg'} font-semibold tracking-tight text-ink`}>{candidate.name}</Title>
        <StatusTag eligibility={candidate.eligibility} />
        <CfBadge cf={candidate.cf} label={candidate.cf_label} />
      </div>
      <p className="mt-1 text-sm text-muted">{candidate.summary}</p>

      {reasons.length > 0 && (
        <div className="mt-4">
          <p className="text-sm font-medium text-ink">Why it fits your answers</p>
          <ul className="mt-1 space-y-1 text-sm text-ink">
            {reasons.map((r) => (
              <li key={r.rule} className="flex gap-2">
                <span aria-hidden className="text-ok">+</span>
                <span>
                  {r.reason} <span className="font-mono text-xs text-muted">{r.rule}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {against.length > 0 && (
        <div className="mt-3">
          <p className="text-sm font-medium text-ink">Counts against it</p>
          <ul className="mt-1 space-y-1 text-sm text-ink">
            {against.map((r) => (
              <li key={r.rule} className="flex gap-2">
                <span aria-hidden className="text-bad">−</span>
                <span>
                  {r.reason} <span className="font-mono text-xs text-muted">{r.rule}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {candidate.conditions.length > 0 && (
        <div className="mt-3 rounded-lg border border-warn/25 bg-warn-tint px-3 py-2">
          <p className="text-sm font-medium text-warn">Depends on information you have not confirmed</p>
          <ul className="mt-1 list-disc pl-5 text-sm text-ink">
            {candidate.conditions.map((c) => (
              <li key={`${c.rule}-${c.question}`}>{c.reason}</li>
            ))}
          </ul>
        </div>
      )}

      {candidate.pipeline.length > 0 && (
        <div className="mt-4">
          <p className="text-sm font-medium text-ink">Recommended as a pipeline</p>
          <ol className="mt-1 list-decimal space-y-0.5 pl-5 text-sm text-ink">
            {candidate.pipeline.map((p) => (
              <li key={p.step}>{p.step}</li>
            ))}
          </ol>
        </div>
      )}

      <dl className="mt-4 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[auto_1fr]">
        <dt className="font-medium text-ink">Main trade-off</dt>
        <dd className="text-muted">{candidate.tradeoff}</dd>
        {candidate.complexity.length > 0 && (
          <>
            <dt className="font-medium text-ink">Cost</dt>
            <dd className="text-muted">
              {candidate.complexity.map((c) => (
                <span key={c.case} className="mr-3 inline-block">
                  {c.case}: <span className="font-mono text-ink">{c.bound}</span>
                  <span className="text-xs"> ({c.assumptions})</span>
                </span>
              ))}
            </dd>
          </>
        )}
        {candidate.memory && (
          <>
            <dt className="font-medium text-ink">Memory</dt>
            <dd className="text-muted">{candidate.memory}</dd>
          </>
        )}
        <dt className="font-medium text-ink">Variant assumed</dt>
        <dd className="text-muted">{candidate.variant}</dd>
      </dl>

      {candidate.notes.length > 0 && (
        <ul className="mt-3 space-y-1 border-t border-line pt-3 text-sm text-muted">
          {candidate.notes.map((n) => (
            <li key={n}>Note: {n}</li>
          ))}
        </ul>
      )}
    </article>
  )
}
