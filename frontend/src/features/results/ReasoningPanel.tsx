import type { RecommendationResult } from '../../types/api'

/** What each kind of rule does, in plain words. */
const ACTION: Record<string, string> = {
  validation: 'checked your answers fit together',
  derivation: 'worked out a fact from your answers',
  exclusion: 'ruled out an option',
  condition: 'marked an option as uncertain',
  question: 'chose which questions to ask',
  suitability: 'scored how well an option suits you',
  explanation: 'added advice or a note',
}

/** The rules the system applied, in the order it applied them. */
export function ReasoningPanel({ result }: { result: RecommendationResult }) {
  return (
    <div className="text-sm">
      <p className="text-muted">
        The system applied {result.trace.length} rules to your answers, in this order. Every rule is listed on the Knowledge base page.
      </p>
      <ol className="mt-3 max-h-80 space-y-1 overflow-y-auto rounded-lg border border-line bg-page p-3">
        {result.trace.map((t, i) => (
          <li key={t.cycle} className="flex gap-3">
            <span className="w-6 shrink-0 text-right text-muted">{i + 1}.</span>
            <span className="w-20 shrink-0 font-mono text-xs leading-5 text-ink">{t.rule}</span>
            <span className="text-muted">{ACTION[t.type] ?? t.type}</span>
          </li>
        ))}
      </ol>
    </div>
  )
}
