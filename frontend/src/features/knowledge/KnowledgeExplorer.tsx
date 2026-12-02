import { Plus, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api, ApiError } from '../../api/client'
import { ErrorBanner } from '../../components/ErrorBanner'
import type { CategoryId, KnowledgeOverview, ModuleKnowledge, RuleMeta, UserRuleIn } from '../../types/api'
import { RuleEditor } from './RuleEditor'

type Tab = 'rules' | 'algorithms' | 'heuristics' | 'sources'

/** The knowledge base: rules (add your own, switch built-in ones off), algorithms, thresholds and sources. */
export function KnowledgeExplorer() {
  const [data, setData] = useState<KnowledgeOverview | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [moduleId, setModuleId] = useState<string>('sorting')
  const [tab, setTab] = useState<Tab>('rules')
  const [typeFilter, setTypeFilter] = useState('all')
  const [attempt, setAttempt] = useState(0)
  const [editing, setEditing] = useState(false)
  const [notice, setNotice] = useState('')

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
  const reload = () => setAttempt((a) => a + 1)
  const run = async (work: () => Promise<unknown>, done: string) => {
    setNotice('')
    try {
      await work()
      setNotice(done)
      reload()
    } catch (err) {
      setNotice(err instanceof Error ? err.message : 'The change could not be saved.')
    }
  }
  const saveRule = async (category: CategoryId, rule: UserRuleIn) => {
    const saved = await api.addRule(category, rule)
    setEditing(false)
    setNotice(`Rule ${saved.id} added. It is used in every new consultation.`)
    reload()
  }
  const provisional = data.modules.flatMap((m) => m.rules).filter((r) => r.status === 'provisional').length
  const total = data.modules.reduce((n, m) => n + m.rules.length, 0)

  return (
    <div className="space-y-6">
      <header className="max-w-3xl">
        <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-ink">Knowledge base</h1>
        <p className="mt-2 text-muted">
          Every rule the system can use, with its conditions and sources. {total} rules in total; {provisional} are{' '}
          <strong className="text-warn">provisional</strong> rules of thumb that have not yet been reviewed by an expert.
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
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="text-sm text-muted">
              Rule type{' '}
              <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="ml-1 rounded-md border border-line bg-surface px-2 py-1 text-ink">
                <option value="all">All ({module.rules.length})</option>
                {data.rule_types.map((t) => (
                  <option key={t} value={t}>
                    {t} ({module.rule_counts[t] ?? 0})
                  </option>
                ))}
              </select>
            </label>
            {!editing && (
              <button
                type="button"
                onClick={() => setEditing(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-primary-hover"
              >
                <Plus aria-hidden className="size-4" /> Add a rule
              </button>
            )}
          </div>
          {notice && (
            <p role="status" className="rounded-lg border border-primary/30 bg-primary-tint px-3 py-2 text-sm text-ink">
              {notice}
            </p>
          )}
          {editing && <RuleEditor module={module} onSave={saveRule} onCancel={() => setEditing(false)} />}
          <ul className="space-y-3">
            {module.rules
              .filter((r) => typeFilter === 'all' || r.type === typeFilter)
              .map((r) => (
                <RuleCard
                  key={r.id}
                  rule={r}
                  onToggle={(enabled) => run(() => api.setRuleEnabled(module.id, r.id, enabled), `${r.id} switched ${enabled ? 'on' : 'off'}.`)}
                  onDelete={() => run(() => api.deleteRule(module.id, r.id), `${r.id} deleted.`)}
                />
              ))}
          </ul>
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

function RuleCard({ rule, onToggle, onDelete }: { rule: RuleMeta; onToggle: (enabled: boolean) => void; onDelete: () => void }) {
  return (
    <li className={`rounded-xl border bg-surface p-4 text-sm ${rule.enabled ? 'border-line' : 'border-dashed border-line opacity-60'}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs font-semibold text-ink">{rule.id}</span>
        <span className="rounded-full bg-page px-2 py-0.5 text-xs text-muted">{rule.type}</span>
        <span className={`text-xs ${rule.status === 'provisional' ? 'text-warn' : rule.user ? 'text-primary' : 'text-ok'}`}>
          {rule.user ? 'added by you' : rule.status}
        </span>
        {rule.weight !== null && (
          <span className="font-mono text-xs text-muted">
            weight {rule.weight > 0 ? '+' : ''}
            {rule.weight}
          </span>
        )}
        <span className="ml-auto flex items-center gap-2">
          {rule.switchable && (
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-muted">
              <input type="checkbox" checked={rule.enabled} onChange={(e) => onToggle(e.target.checked)} className="size-4 accent-primary" />
              {rule.enabled ? 'On' : 'Off'}
            </label>
          )}
          {rule.user && (
            <button type="button" onClick={onDelete} className="inline-flex items-center gap-1 text-xs font-medium text-bad hover:underline">
              <Trash2 aria-hidden className="size-3.5" /> Delete
            </button>
          )}
        </span>
      </div>
      {rule.spec?.title && <p className="mt-2 font-medium text-ink">{rule.spec.title}</p>}
      <p className="mt-2 text-ink">
        <span className="font-semibold text-primary">IF </span>
        {rule.conditions}
      </p>
      <p className="mt-1 text-ink">
        <span className="font-semibold text-primary">THEN </span>
        {rule.conclusion}
      </p>
      <p className="mt-1 text-muted">{rule.explanation}</p>
      <p className="mt-2 font-mono text-xs text-muted">{rule.sources.join(', ')}</p>
    </li>
  )
}
