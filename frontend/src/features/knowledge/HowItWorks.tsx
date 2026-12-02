/** Demonstration view: architecture and how the lecture's ES characteristics appear in the app. */

const FEATURES: { feature: string; where: string }[] = [
  { feature: 'Bounded domain', where: 'Three bounded modules (in-memory sorting, collection and graph search, tabular supervised ML). Each states its scope; anything outside it gets an honest "unsupported" answer.' },
  { feature: 'System-led questioning', where: 'Question rules (type "question") decide what to ask next; follow-ups appear only when an answer makes them relevant, with "Why are you asking?".' },
  { feature: 'Incomplete information', where: '"Not sure" is a first-class answer. Candidates whose essential condition is unknown become Conditional, never silently compatible or excluded.' },
  { feature: 'Alternative solutions', where: 'Alternatives are recomputed from every candidate that passes the same eligibility checks. No fixed algorithm-to-algorithm pairs.' },
  { feature: 'Uncertainty', where: 'MYCIN-style certainty factors with documented weights, premise certainty propagated from derived facts, and a guard against double-counting correlated evidence.' },
  { feature: 'Recommendations, not exact answers', where: 'Results show support labels, trade-offs, ties and conditions. ML results are candidate pipelines to evaluate; no accuracy is promised.' },
  { feature: 'Expert heuristics', where: 'Suitability rules encode practical judgement (thresholds, ratings), all marked provisional until reviewed by a local expert.' },
  { feature: 'Explainability', where: 'Every reason names the rule that produced it; the reasoning trace lists derived facts, fired rules, CF clusters and "Why not the others?".' },
  { feature: 'Conflict set and conflict resolution', where: 'The instrumented Experta agenda is snapshotted each cycle; salience orders validation > derivation > exclusion > condition > question > suitability > explanation.' },
  { feature: 'Forward chaining', where: 'Answers → derived facts → eligibility → suitability support → ranking, executed by Experta. Working memory is rebuilt from the current answers on every evaluation.' },
]

export function HowItWorks() {
  return (
    <div className="space-y-10">
      <header className="max-w-3xl">
        <h1 className="text-3xl font-semibold tracking-tight text-ink">How AlgoRhythm reasons</h1>
        <p className="mt-2 text-muted">
          A demonstration view of the expert-system architecture. The normal consultation flow stays free of this detail.
        </p>
      </header>

      <section aria-labelledby="arch-heading">
        <h2 id="arch-heading" className="text-lg font-semibold text-ink">Architecture</h2>
        <div className="mt-4 grid gap-3 md:grid-cols-3">
          {[
            { t: 'User interface', d: 'React consultation: collects answers, shows questions the engine asks, renders results. Holds no recommendation rules.' },
            { t: 'Inference engine', d: 'Experta forward chaining with salience-based conflict resolution, plus AlgoRhythm\'s CF aggregation and explanation assembly (FastAPI service).' },
            { t: 'Knowledge base', d: 'Per-module JSON files (algorithms, questions, thresholds) and Python rule modules, each rule with sources and review status.' },
          ].map((b, i) => (
            <div key={b.t} className="relative rounded-xl border border-line bg-surface p-4">
              <p className="font-mono text-xs text-primary">{i + 1}</p>
              <p className="font-semibold text-ink">{b.t}</p>
              <p className="mt-1 text-sm text-muted">{b.d}</p>
            </div>
          ))}
        </div>
        <ol className="mt-4 flex flex-wrap items-center gap-2 text-sm text-ink">
          {['Validate answers', 'Detect conflicts', 'Derive facts', 'Decide eligibility', 'Ask about critical unknowns', 'Apply heuristics', 'Rank', 'Explain'].map((s, i, all) => (
            <li key={s} className="flex items-center gap-2">
              <span className="rounded-full border border-line bg-surface px-3 py-1">{s}</span>
              {i < all.length - 1 && <span aria-hidden className="text-muted">→</span>}
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="eligibility-heading">
        <h2 id="eligibility-heading" className="text-lg font-semibold text-ink">Three separate judgements</h2>
        <dl className="mt-3 grid gap-3 text-sm md:grid-cols-3">
          <div className="rounded-xl border border-line bg-surface p-4">
            <dt className="font-semibold text-ink">Eligibility</dt>
            <dd className="mt-1 text-muted">Compatible, Conditional (an essential fact is unknown) or Excluded (an essential fact is violated). Decided first, by exclusion and condition rules.</dd>
          </div>
          <div className="rounded-xl border border-line bg-surface p-4">
            <dt className="font-semibold text-ink">Suitability</dt>
            <dd className="mt-1 text-muted">How well an eligible candidate matches your preferences and the situation, from suitability rules.</dd>
          </div>
          <div className="rounded-xl border border-line bg-surface p-4">
            <dt className="font-semibold text-ink">Certainty factor</dt>
            <dd className="mt-1 text-muted">Heuristic support for "this candidate suits you". Not correctness, not runtime, not model accuracy. It never overrides an exclusion.</dd>
          </div>
        </dl>
      </section>

      <section aria-labelledby="features-heading">
        <h2 id="features-heading" className="text-lg font-semibold text-ink">Expert-system characteristics in the application</h2>
        <div className="mt-3 overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line bg-page text-muted">
              <tr>
                <th className="px-4 py-2 font-medium">Characteristic</th>
                <th className="px-4 py-2 font-medium">Where you can observe it</th>
              </tr>
            </thead>
            <tbody>
              {FEATURES.map((f) => (
                <tr key={f.feature} className="border-b border-line align-top last:border-0">
                  <th scope="row" className="px-4 py-2 font-medium text-ink">{f.feature}</th>
                  <td className="px-4 py-2 text-muted">{f.where}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
