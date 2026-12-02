import { useEffect, useState } from 'react'
import { api, ApiError } from '../../api/client'
import { ErrorBanner } from '../../components/ErrorBanner'
import type { KnowledgeOverview, ModuleKnowledge } from '../../types/api'

type Tab = 'rules' | 'algorithms' | 'heuristics' | 'sources'

/** Read-only view of the knowledge base: rules with review status, algorithms, sources. */
export function KnowledgeExplorer() {
  const [data, setData] = useState<KnowledgeOverview | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [moduleId, setModuleId] = useState<string>('sorting')
  const [tab, setTab] = useState<Tab>('rules')
  const [typeFilter, setTypeFilter] = useState('all')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    api
      .knowledge()
      .then((d) => active && setData(d))
      .catch((e: unknown) => active && setError(e instanceof ApiError ? e : new ApiError('Unexpected error.', 0)))
    return () => {
      active = false
    }
  }, [attempt])

  if (error) return <ErrorBanner error={error} onRetry={() => { setError(null); setAttempt((a) => a + 1) }} />
  if (!data) return <p role="status" className="text-muted">Loading the knowledge base...</p>

  const module = data.modules.find((m) => m.id === moduleId) as ModuleKnowledge
  const provisional = data.modules.flatMap((m) => m.rules).filter((r) => r.status === 'provisional').length
  const total = data.modules.reduce((n, m) => n + m.rules.length, 0)

  return (
    <div className="space-y-6">
      <header className="max-w-3xl">
        <h1 className="text-3xl font-semibold tracking-tight text-ink">Knowledge base</h1>
        <p className="mt-2 text-muted">
          Every rule the inference engine can fire, with its salience, conditions, sources and review status. {total} rules in
          total; {provisional} are <strong className="text-warn">provisional</strong> practical heuristics awaiting review by a local
          lecturer or developer. No rule has been expert-reviewed yet.
        </p>
      </header>

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Knowledge module">
        {data.modules.map((m) => (
          <button
            key={m.id}
            role="tab"
            aria-selected={m.id === moduleId}
            onClick={() => setModuleId(m.id)}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${
              m.id === moduleId ? 'border-primary bg-primary text-on-primary' : 'border-line bg-surface text-muted hover:border-primary/60'
            }`}
          >
            {m.title}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap gap-4 border-b border-line text-sm" role="tablist" aria-label="Section">
        {(['rules', 'algorithms', 'heuristics', 'sources'] as Tab[]).map((t) => (
          <button
            key={t}
            role="tab"
            aria-selected={t === tab}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 px-1 pb-2 capitalize ${t === tab ? 'border-primary font-semibold text-primary' : 'border-transparent text-muted hover:text-ink'}`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'rules' && (
        <div className="space-y-3">
          <label className="text-sm text-muted">
            Rule type{' '}
            <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="ml-1 rounded-md border border-line bg-surface px-2 py-1 text-ink">
              <option value="all">All ({module.rules.length})</option>
              {data.rule_types.map((t) => (
                <option key={t} value={t}>
                  {t} ({module.rule_counts[t] ?? 0}) · salience {data.salience[t]}
                </option>
              ))}
            </select>
          </label>
          <div className="overflow-x-auto rounded-xl border border-line bg-surface">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="border-b border-line bg-page text-muted">
                <tr>
                  <th className="px-3 py-2 font-medium">Rule</th>
                  <th className="px-3 py-2 font-medium">Type</th>
                  <th className="px-3 py-2 font-medium">IF</th>
                  <th className="px-3 py-2 font-medium">THEN</th>
                  <th className="px-3 py-2 font-medium">Weight</th>
                  <th className="px-3 py-2 font-medium">Status</th>
                  <th className="px-3 py-2 font-medium">Sources</th>
                </tr>
              </thead>
              <tbody>
                {module.rules
                  .filter((r) => typeFilter === 'all' || r.type === typeFilter)
                  .map((r) => (
                    <tr key={r.id} className="border-b border-line align-top last:border-0">
                      <td className="px-3 py-2 font-mono text-xs text-ink">{r.id}</td>
                      <td className="px-3 py-2 text-muted">
                        {r.type} <span className="font-mono text-xs">s{r.salience}</span>
                      </td>
                      <td className="px-3 py-2 text-ink">{r.conditions}</td>
                      <td className="px-3 py-2 text-muted">{r.conclusion}</td>
                      <td className="px-3 py-2 font-mono text-xs">
                        {r.weight === null ? '-' : `${r.weight > 0 ? '+' : ''}${r.weight}`}
                        {r.dimension && <span className="block text-muted">{r.dimension}</span>}
                      </td>
                      <td className="px-3 py-2">
                        <span className={r.status === 'provisional' ? 'text-warn' : 'text-ok'}>{r.status}</span>
                      </td>
                      <td className="px-3 py-2 font-mono text-xs text-muted">{r.sources.join(', ')}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'algorithms' && (
        <ul className="grid gap-4 lg:grid-cols-2">
          {module.algorithms.map((a) => (
            <li key={a.id} className="rounded-xl border border-line bg-surface p-4 text-sm">
              <p className="font-semibold text-ink">{a.name}</p>
              <p className="text-xs text-muted">{a.family} · {a.variant}</p>
              <p className="mt-2 text-ink">{a.summary}</p>
              <ul className="mt-2 space-y-0.5 text-muted">
                {a.complexity.map((c) => (
                  <li key={c.case}>
                    {c.case}: <span className="font-mono text-ink">{c.bound}</span> ({c.assumptions})
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-muted">Limitations: {a.limitations.join('; ')}</p>
              <p className="mt-2 font-mono text-xs text-muted">{a.sources.join(', ')}</p>
            </li>
          ))}
        </ul>
      )}

      {tab === 'heuristics' && (
        <ul className="space-y-2 text-sm">
          {module.heuristics.map((h) => (
            <li key={h.id} className="rounded-lg border border-line bg-surface px-4 py-2">
              <span className="font-mono text-ink">{h.id} = {h.value.toLocaleString()}</span>{' '}
              <span className="text-warn">({h.status})</span>
              <p className="text-muted">{h.note}</p>
            </li>
          ))}
        </ul>
      )}

      {tab === 'sources' && (
        <ul className="space-y-2 text-sm">
          {data.sources.map((s) => (
            <li key={s.id} className="rounded-lg border border-line bg-surface px-4 py-2">
              <span className="font-mono text-xs text-primary">{s.id}</span>
              <p className="text-ink">
                {s.citation}{' '}
                {s.url && (
                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-primary underline">
                    link
                  </a>
                )}
              </p>
              <p className="text-muted">Used for: {s.used_for}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
