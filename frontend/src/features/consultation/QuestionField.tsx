import { HelpCircle } from 'lucide-react'
import { useId, useState } from 'react'
import type { AnswerValue, Question, RangeValue } from '../../types/api'
import { UNKNOWN } from '../../types/api'

interface QuestionFieldProps {
  question: Question
  value: AnswerValue | undefined
  error?: string
  onChange: (value: AnswerValue | null) => void
  /** Position on the page, shown before the question ("1."). */
  number?: number
}

const tileBase =
  'flex w-full cursor-pointer flex-col rounded-xl border px-4 py-3 text-left transition-colors hover:border-primary/60 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary'
const tileOn = 'border-primary bg-primary-tint'
const tileOff = 'border-line bg-surface'
const GRID = 'grid gap-3 sm:grid-cols-2 lg:grid-cols-4'

export function QuestionField({ question, value, error, onChange, number }: QuestionFieldProps) {
  const id = useId()
  const helpId = `${id}-help`
  const errorId = `${id}-error`
  const describedBy = [question.help ? helpId : '', error ? errorId : ''].filter(Boolean).join(' ') || undefined

  return (
    <fieldset
      className="space-y-4 rounded-2xl border border-line bg-surface p-5 shadow-sm sm:p-6"
      aria-describedby={describedBy}
      aria-invalid={error ? true : undefined}
    >
      <legend className="float-left w-full text-base font-semibold sm:text-lg text-ink">
        {number !== undefined && <span className="text-primary">{number}. </span>}
        {question.prompt}
      </legend>
      {question.help && (
        <p id={helpId} className="clear-both -mt-1 text-sm text-muted">
          {question.help}
        </p>
      )}
      <div className="clear-both" />
      {question.type === 'single' && <SingleChoice question={question} value={value} onChange={onChange} />}
      {question.type === 'multi' && <MultiChoice question={question} value={value} onChange={onChange} />}
      {question.type === 'count' && <CountInput question={question} value={value} onChange={onChange} />}
      {question.type === 'range' && <RangeInput question={question} value={value} onChange={onChange} />}
      {error && (
        <p id={errorId} role="alert" className="text-sm font-medium text-bad">
          {error}
        </p>
      )}
      <details className="text-sm text-muted">
        <summary className="inline-flex items-center gap-1 rounded text-primary hover:underline">
          <HelpCircle aria-hidden className="size-3.5" /> Why are you asking?
        </summary>
        <p className="mt-1 pl-5">
          {question.why}
        </p>
      </details>
    </fieldset>
  )
}

function Tile({
  name,
  checked,
  label,
  description,
  type,
  onSelect,
}: {
  name: string
  checked: boolean
  label: string
  description?: string
  type: 'radio' | 'checkbox'
  onSelect: () => void
}) {
  return (
    <label className={`${tileBase} ${checked ? tileOn : tileOff}`}>
      <input type={type} name={name} checked={checked} onChange={onSelect} className="sr-only" />
      <span className={`font-semibold ${checked ? 'text-primary' : 'text-ink'}`}>{label}</span>
      {description && <span className="mt-1 text-sm text-muted">{description}</span>}
    </label>
  )
}

function SingleChoice({ question, value, onChange }: Omit<QuestionFieldProps, 'error'>) {
  const name = useId()
  return (
    <div className={GRID}>
      {question.options.map((o) => (
        <Tile
          key={o.id}
          name={name}
          type="radio"
          checked={value === o.id}
          label={o.label}
          description={o.description}
          onSelect={() => onChange(o.id)}
        />
      ))}
      {question.allow_unknown && (
        <Tile name={name} type="radio" checked={value === UNKNOWN} label={question.unknown_label} onSelect={() => onChange(UNKNOWN)} />
      )}
    </div>
  )
}

function MultiChoice({ question, value, onChange }: Omit<QuestionFieldProps, 'error'>) {
  const name = useId()
  const selected = Array.isArray(value) ? value : []
  const toggle = (optionId: string, exclusive: boolean) => {
    if (selected.includes(optionId)) {
      const rest = selected.filter((v) => v !== optionId)
      onChange(rest.length ? rest : null)
      return
    }
    // An exclusive option ("None of these") replaces every other choice, and vice versa.
    const exclusiveIds = question.options.filter((o) => o.exclusive).map((o) => o.id)
    onChange(exclusive ? [optionId] : [...selected.filter((v) => !exclusiveIds.includes(v)), optionId])
  }
  return (
    <div className={GRID}>
      {question.options.map((o) => (
        <Tile
          key={o.id}
          name={name}
          type="checkbox"
          checked={selected.includes(o.id)}
          label={o.label}
          description={o.description}
          onSelect={() => toggle(o.id, o.exclusive)}
        />
      ))}
      {question.allow_unknown && (
        <Tile
          name={`${name}-unknown`}
          type="checkbox"
          checked={value === UNKNOWN}
          label={question.unknown_label}
          onSelect={() => onChange(value === UNKNOWN ? null : UNKNOWN)}
        />
      )}
    </div>
  )
}

function parseNumber(raw: string, integer: boolean): number | null {
  const trimmed = raw.replace(/,/g, '').trim()
  if (trimmed === '') return null
  const n = Number(trimmed)
  if (!Number.isFinite(n)) return null
  if (integer && !Number.isInteger(n)) return null
  return n
}

function CountInput({ question, value, onChange }: Omit<QuestionFieldProps, 'error'>) {
  const inputId = useId()
  const isUnknown = value === UNKNOWN
  const [draft, setDraft] = useState(typeof value === 'number' ? String(value) : '')
  const [invalid, setInvalid] = useState(false)

  const commit = (raw: string) => {
    setDraft(raw)
    const n = parseNumber(raw, question.integer)
    const inRange = n !== null && (question.min === null || n >= question.min) && (question.max === null || n <= question.max)
    setInvalid(raw.trim() !== '' && !inRange)
    onChange(inRange ? n : null)
  }

  const pick = (n: number) => {
    setDraft('')
    setInvalid(false)
    onChange(n)
  }
  const isPreset = typeof value === 'number' && question.presets.some((p) => p.value === value)
  const name = useId()

  return (
    <div className="space-y-3">
      <div className={GRID}>
        {question.presets.map((p) => (
          <Tile key={p.label} name={name} type="radio" checked={value === p.value} label={p.label} description={p.description} onSelect={() => pick(p.value)} />
        ))}
        {question.allow_unknown && (
          <Tile
            name={name}
            type="radio"
            checked={isUnknown}
            label={question.unknown_label}
            onSelect={() => {
              setDraft('')
              setInvalid(false)
              onChange(UNKNOWN)
            }}
          />
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <label htmlFor={inputId} className="text-muted">
          Or type the number:
        </label>
        <input
          id={inputId}
          inputMode="numeric"
          value={isUnknown || isPreset ? '' : draft}
          onChange={(e) => commit(e.target.value)}
          aria-invalid={invalid || undefined}
          placeholder="e.g. 5000"
          className="w-32 rounded-lg border border-line bg-surface px-3 py-1.5 font-mono text-ink"
        />
        {question.unit && <span className="text-muted">{question.unit}</span>}
      </div>
      {invalid && (
        <p className="text-sm text-bad" role="alert">
          Enter a {question.integer ? 'whole ' : ''}number
          {question.min !== null ? ` from ${question.min.toLocaleString()}` : ''}.
        </p>
      )}
    </div>
  )
}

function RangeInput({ question, value, onChange }: Omit<QuestionFieldProps, 'error'>) {
  const minId = useId()
  const maxId = useId()
  const isUnknown = value === UNKNOWN
  const current = typeof value === 'object' && value !== null && !Array.isArray(value) ? (value as RangeValue) : null
  const [low, setLow] = useState(current ? String(current.min) : '')
  const [high, setHigh] = useState(current ? String(current.max) : '')
  const lo = parseNumber(low, question.integer)
  const hi = parseNumber(high, question.integer)
  const reversed = lo !== null && hi !== null && lo > hi

  const update = (nextLow: string, nextHigh: string) => {
    setLow(nextLow)
    setHigh(nextHigh)
    const a = parseNumber(nextLow, question.integer)
    const b = parseNumber(nextHigh, question.integer)
    onChange(a !== null && b !== null && a <= b ? { min: a, max: b } : null)
  }

  const field = 'w-36 rounded-lg border border-line bg-surface px-3 py-2 font-mono text-ink disabled:bg-page'
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label htmlFor={minId} className="block text-sm text-muted">
            Smallest key
          </label>
          <input id={minId} inputMode="numeric" className={field} disabled={isUnknown} value={isUnknown ? '' : low} onChange={(e) => update(e.target.value, high)} />
        </div>
        <div>
          <label htmlFor={maxId} className="block text-sm text-muted">
            Largest key
          </label>
          <input id={maxId} inputMode="numeric" className={field} disabled={isUnknown} value={isUnknown ? '' : high} onChange={(e) => update(low, e.target.value)} />
        </div>
        {question.allow_unknown && (
          <button
            type="button"
            aria-pressed={isUnknown}
            onClick={() => onChange(isUnknown ? null : UNKNOWN)}
            className={`rounded-full border px-3 py-1.5 text-sm ${
              isUnknown ? 'border-primary bg-primary-tint text-primary' : 'border-line bg-surface text-muted hover:border-primary/60'
            }`}
          >
            {question.unknown_label}
          </button>
        )}
      </div>
      {reversed && (
        <p role="alert" className="text-sm text-bad">
          The smallest key must not exceed the largest key.
        </p>
      )}
    </div>
  )
}
