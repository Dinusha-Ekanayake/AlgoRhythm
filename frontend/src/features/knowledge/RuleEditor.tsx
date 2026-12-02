import { Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import type { CategoryId, EditorQuestion, ModuleKnowledge, RuleAction, RuleCondition, UserRuleIn } from '../../types/api'
import { UNKNOWN } from '../../types/api'

interface RuleEditorProps {
  module: ModuleKnowledge
  onSave: (category: CategoryId, rule: UserRuleIn) => Promise<void>
  onCancel: () => void
}

const ACTION_TEXT: Record<RuleAction, { label: string; description: string }> = {
  support: { label: 'Recommend more', description: 'Raise the confidence of the chosen algorithms' },
  penalise: { label: 'Recommend less', description: 'Lower the confidence of the chosen algorithms' },
  exclude: { label: 'Rule out', description: 'Never recommend the chosen algorithms in this situation' },
  note: { label: 'Add advice', description: 'Show a note with the result' },
}

const field = 'w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink'

function defaultCondition(q: EditorQuestion): RuleCondition {
  if (q.type === 'count') return { question: q.id, operator: 'at_least', value: 1000 }
  return { question: q.id, operator: q.type === 'multi' ? 'includes' : 'is', value: q.options[0]?.id ?? UNKNOWN }
}

/** Form for a new IF ... THEN ... rule. The backend validates it again before saving. */
export function RuleEditor({ module, onSave, onCancel }: RuleEditorProps) {
  const questions = module.editor.questions
  const [conditions, setConditions] = useState<RuleCondition[]>([defaultCondition(questions[0])])
  const [action, setAction] = useState<RuleAction>('support')
  const [candidates, setCandidates] = useState<string[]>([])
  const [strength, setStrength] = useState(0.5)
  const [explanation, setExplanation] = useState('')
  const [title, setTitle] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const questionOf = (id: string) => questions.find((q) => q.id === id) ?? questions[0]
  const updateCondition = (i: number, next: RuleCondition) => setConditions((cs) => cs.map((c, j) => (j === i ? next : c)))
  const toggleCandidate = (id: string) => setCandidates((cs) => (cs.includes(id) ? cs.filter((c) => c !== id) : [...cs, id]))

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (action !== 'note' && candidates.length === 0) return setError('Choose at least one algorithm.')
    if (!explanation.trim()) return setError('Write a short explanation; it is shown to users when the rule fires.')
    setSaving(true)
    try {
      await onSave(module.id, { title, conditions, action, candidates, strength, explanation })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The rule could not be saved.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-5 rounded-2xl border border-primary/40 bg-surface p-5 shadow-sm sm:p-6" aria-label="New rule">
      <div>
        <h2 className="text-lg font-semibold text-ink">New rule for {module.title}</h2>
        <p className="mt-1 text-sm text-muted">
          A rule says: IF these answers are given, THEN do something to these algorithms. It takes effect immediately.
        </p>
      </div>

      <label className="block text-sm">
        <span className="font-medium text-ink">Name (optional)</span>
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={300} className={`mt-1 ${field}`} placeholder="e.g. Team prefers library sorts" />
      </label>

      <fieldset className="space-y-3">
        <legend className="text-sm font-semibold text-primary">IF (all of these are true)</legend>
        {conditions.map((c, i) => {
          const q = questionOf(c.question)
          return (
            <div key={i} className="grid gap-2 rounded-xl border border-line p-3 sm:grid-cols-[1fr_1fr_auto]">
              <select
                aria-label={`Condition ${i + 1} question`}
                className={field}
                value={c.question}
                onChange={(e) => updateCondition(i, defaultCondition(questionOf(e.target.value)))}
              >
                {questions.map((qq) => (
                  <option key={qq.id} value={qq.id}>
                    {qq.prompt}
                  </option>
                ))}
              </select>
              {q.type === 'count' ? (
                <div className="flex gap-2">
                  <select
                    aria-label={`Condition ${i + 1} comparison`}
                    className={field}
                    value={c.operator}
                    onChange={(e) => updateCondition(i, { ...c, operator: e.target.value as RuleCondition['operator'] })}
                  >
                    <option value="at_least">is at least</option>
                    <option value="at_most">is at most</option>
                  </select>
                  <input
                    aria-label={`Condition ${i + 1} number`}
                    inputMode="numeric"
                    className={field}
                    value={c.value}
                    onChange={(e) => updateCondition(i, { ...c, value: Number(e.target.value.replace(/,/g, '')) || 0 })}
                  />
                </div>
              ) : (
                <select
                  aria-label={`Condition ${i + 1} answer`}
                  className={field}
                  value={String(c.value)}
                  onChange={(e) => updateCondition(i, { ...c, value: e.target.value })}
                >
                  {q.options.map((o) => (
                    <option key={o.id} value={o.id}>
                      {q.type === 'multi' ? `includes: ${o.label}` : o.label}
                    </option>
                  ))}
                  {q.type === 'single' && q.allow_unknown && <option value={UNKNOWN}>{q.unknown_label}</option>}
                </select>
              )}
              <button
                type="button"
                onClick={() => setConditions((cs) => cs.filter((_, j) => j !== i))}
                disabled={conditions.length === 1}
                aria-label={`Remove condition ${i + 1}`}
                className="grid place-items-center rounded-lg px-2 text-muted hover:text-bad disabled:opacity-30"
              >
                <Trash2 aria-hidden className="size-4" />
              </button>
            </div>
          )
        })}
        {conditions.length < 6 && (
          <button
            type="button"
            onClick={() => setConditions((cs) => [...cs, defaultCondition(questions[0])])}
            className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline"
          >
            <Plus aria-hidden className="size-4" /> Add another condition
          </button>
        )}
      </fieldset>

      <fieldset className="space-y-3">
        <legend className="text-sm font-semibold text-primary">THEN</legend>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {(module.editor.actions as RuleAction[]).map((a) => (
            <label
              key={a}
              className={`flex cursor-pointer flex-col rounded-xl border px-4 py-3 ${action === a ? 'border-primary bg-primary-tint' : 'border-line bg-surface hover:border-primary/60'}`}
            >
              <input type="radio" name="rule-action" className="sr-only" checked={action === a} onChange={() => setAction(a)} />
              <span className={`font-semibold ${action === a ? 'text-primary' : 'text-ink'}`}>{ACTION_TEXT[a].label}</span>
              <span className="mt-1 text-sm text-muted">{ACTION_TEXT[a].description}</span>
            </label>
          ))}
        </div>
        {(action === 'support' || action === 'penalise') && (
          <label className="block text-sm">
            <span className="font-medium text-ink">
              Strength: {strength.toFixed(2)} <span className="font-normal text-muted">(0.05 = slight, 1 = very strong)</span>
            </span>
            <input type="range" min={0.05} max={1} step={0.05} value={strength} onChange={(e) => setStrength(Number(e.target.value))} className="mt-1 w-full accent-primary" />
          </label>
        )}
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="text-sm font-semibold text-primary">FOR {action === 'note' ? '(optional: leave empty for a general note)' : ''}</legend>
        <div className="flex flex-wrap gap-2">
          {module.algorithms.map((a) => (
            <label
              key={a.id}
              className={`cursor-pointer rounded-full border px-3 py-1 text-sm ${candidates.includes(a.id) ? 'border-primary bg-primary-tint text-primary' : 'border-line text-muted hover:border-primary/60'}`}
            >
              <input type="checkbox" className="sr-only" checked={candidates.includes(a.id)} onChange={() => toggleCandidate(a.id)} />
              {a.name}
            </label>
          ))}
        </div>
      </fieldset>

      <label className="block text-sm">
        <span className="font-medium text-ink">Explanation shown to users</span>
        <textarea
          value={explanation}
          onChange={(e) => setExplanation(e.target.value)}
          maxLength={300}
          rows={2}
          className={`mt-1 ${field}`}
          placeholder="e.g. Our servers run Python, so the built-in sort is preferred."
        />
      </label>

      {error && (
        <p role="alert" className="text-sm font-medium text-bad">
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={saving} className="rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-on-primary hover:bg-primary-hover disabled:opacity-50">
          {saving ? 'Saving...' : 'Save rule'}
        </button>
        <button type="button" onClick={onCancel} className="rounded-lg px-3 py-2 text-sm font-medium text-muted hover:text-ink">
          Cancel
        </button>
      </div>
    </form>
  )
}
