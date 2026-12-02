import type { ConsultationResult } from '../../types/api'

/** What each kind of rule does, and its place in the priority order (1 fires first). */
const KIND: Record<string, { word: string; order: number }> = {
  validation: { word: 'check answers', order: 1 },
  derivation: { word: 'work out a fact', order: 2 },
  exclusion: { word: 'rule out', order: 3 },
  condition: { word: 'mark uncertain', order: 4 },
  question: { word: 'ask', order: 5 },
  suitability: { word: 'score', order: 6 },
  explanation: { word: 'advise', order: 7 },
}

/** Moments in the run when several different rules were ready at once (the conflict set), and which one fired. */
const MAX_SNAPSHOTS = 8

export function ConflictSetPanel({ result }: { result: ConsultationResult }) {
  const contested = result.agenda.filter((a) => new Set(a.members.map((m) => m.rule)).size > 1)
  return (
    <div className="space-y-3 text-sm">
      <p className="text-muted">
        When several rules match at the same time, they form the <strong className="text-ink">conflict set</strong>. The inference
        engine resolves the conflict by priority: check answers, work out facts, rule out, mark uncertain, ask, score, advise. That is
        why an algorithm that cannot work is always removed before any preference is counted. This happened {contested.length} times
        in your consultation:
      </p>
      <ol className="space-y-2">
        {contested.slice(0, MAX_SNAPSHOTS).map((a) => (
          <li key={a.cycle} className="rounded-xl border border-line p-3">
            <p className="text-xs text-muted">
              Step {a.cycle}: {a.size} rules ready, fired <span className="font-mono font-semibold text-primary">{a.selected}</span>
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {a.members.map((m, i) => (
                <span
                  key={`${m.rule}-${i}`}
                  className={`rounded-md border px-2 py-0.5 text-xs ${i === 0 ? 'border-primary bg-primary-tint text-primary' : 'border-line text-muted'}`}
                >
                  <span className="font-mono">{m.rule}</span> · {KIND[m.type]?.word ?? m.type} (priority {KIND[m.type]?.order ?? '-'})
                  {m.count > 1 ? ` ×${m.count}` : ''}
                </span>
              ))}
            </div>
          </li>
        ))}
      </ol>
      {contested.length > MAX_SNAPSHOTS && <p className="text-xs text-muted">and {contested.length - MAX_SNAPSHOTS} more steps like these.</p>}
    </div>
  )
}
