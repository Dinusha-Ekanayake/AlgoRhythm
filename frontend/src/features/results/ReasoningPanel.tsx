import type { CandidateResult, ConsultationResult } from '../../types/api'

interface ReasoningPanelProps {
  result: ConsultationResult
}

const TYPE_STYLE: Record<string, string> = {
  validation: 'text-bad',
  derivation: 'text-primary',
  exclusion: 'text-bad',
  condition: 'text-warn',
  question: 'text-muted',
  suitability: 'text-ok',
  explanation: 'text-muted',
}

/** Reasoning trace: derived facts, fired rules, agenda snapshots, CF clusters. */
export function ReasoningPanel({ result }: ReasoningPanelProps) {
  const contested = result.agenda.filter((a) => new Set(a.members.map((m) => m.rule)).size > 1)
  const ranked = [...result.compatible, ...result.conditional]
  return (
    <div className="space-y-6 text-sm">
      <section>
        <h4 className="font-semibold text-ink">Derived facts</h4>
        <p className="text-muted">Intermediate conclusions drawn from your answers before any algorithm was judged.</p>
        {result.derived.length === 0 ? (
          <p className="mt-1 text-muted">None for these answers.</p>
        ) : (
          <ul className="mt-2 space-y-1">
            {result.derived.map((d) => (
              <li key={`${d.rule}-${d.name}-${String(d.value)}`} className="font-mono text-xs text-ink">
                {d.name} = {JSON.stringify(d.value)} <span className="text-muted">cf {d.cf.toFixed(2)} · from {d.evidence.join(', ')} · {d.rule}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h4 className="font-semibold text-ink">Conflict resolution on the agenda</h4>
        <p className="text-muted">
          Snapshots of the Experta agenda (the conflict set) when several different rules were activated at once. The rule with
          the highest salience fires first: validation 100, derivation 90, exclusion 80, condition 70, question 60, suitability 40,
          explanation 20. {contested.length} of {result.agenda.length} cycles had competing rules.
        </p>
        <ol className="mt-2 space-y-2">
          {contested.slice(0, 6).map((a) => (
            <li key={a.cycle} className="rounded-lg border border-line bg-page p-2">
              <p className="text-xs text-muted">
                Cycle {a.cycle}: {a.size} activations · fired <span className="font-mono text-ink">{a.selected}</span>
              </p>
              <p className="mt-1 flex flex-wrap gap-1.5">
                {a.members.map((m, i) => (
                  <span
                    key={`${m.rule}-${i}`}
                    className={`rounded border px-1.5 py-0.5 font-mono text-xs ${i === 0 ? 'border-primary bg-primary-tint text-primary' : 'border-line text-muted'}`}
                  >
                    {m.rule} s{m.salience}
                    {m.count > 1 ? ` ×${m.count}` : ''}
                  </span>
                ))}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <h4 className="font-semibold text-ink">Certainty-factor combination</h4>
        <p className="text-muted">
          Supports sharing a dimension or underlying answer are treated as correlated: only the strongest positive and negative
          are kept. Independent clusters are combined with the MYCIN formula.
        </p>
        <div className="mt-2 space-y-3">
          {ranked.filter((c) => c.evidence_clusters.length > 0).map((c) => (
            <ClusterView key={c.id} candidate={c} />
          ))}
        </div>
      </section>

      <section>
        <h4 className="font-semibold text-ink">Fired rules in order ({result.trace.length})</h4>
        <p className="text-muted">A chronological trace of rule firings (not a conflict-set snapshot).</p>
        <ol className="mt-2 max-h-96 space-y-1 overflow-y-auto rounded-lg border border-line bg-page p-2">
          {result.trace.map((t) => (
            <li key={t.cycle} className="font-mono text-xs">
              <span className="text-muted">{String(t.cycle).padStart(3, ' ')}</span>{' '}
              <span className="text-ink">{t.rule}</span> <span className={TYPE_STYLE[t.type] ?? 'text-muted'}>{t.type}</span>
              {t.asserted.length > 0 && <span className="text-muted"> → {t.asserted.join('; ')}</span>}
            </li>
          ))}
        </ol>
      </section>
    </div>
  )
}

function ClusterView({ candidate }: { candidate: CandidateResult }) {
  return (
    <div className="rounded-lg border border-line p-2">
      <p className="font-medium text-ink">
        {candidate.name} <span className="font-mono text-xs text-muted">total CF {candidate.cf?.toFixed(2)}</span>
      </p>
      <ul className="mt-1 space-y-0.5 font-mono text-xs">
        {candidate.evidence_clusters.map((cl, i) => (
          <li key={i} className="text-muted">
            [{cl.dimensions.join(', ')}] → <span className="text-ink">{cl.cf.toFixed(2)}</span> kept{' '}
            {cl.kept.map((k) => `${k.rule} ${k.cf.toFixed(2)}`).join(', ')}
            {cl.discarded.length > 0 && ` · not double-counted: ${cl.discarded.map((d) => d.rule).join(', ')}`}
          </li>
        ))}
      </ul>
    </div>
  )
}
