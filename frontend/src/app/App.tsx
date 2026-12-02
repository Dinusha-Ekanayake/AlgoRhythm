import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client'
import { ErrorBanner } from '../components/ErrorBanner'
import { Wordmark } from '../components/Wordmark'
import { ConsultationStep } from '../features/consultation/ConsultationStep'
import { Home } from '../features/consultation/Home'
import { useConsultation } from '../features/consultation/useConsultation'
import { HowItWorks } from '../features/knowledge/HowItWorks'
import { KnowledgeExplorer } from '../features/knowledge/KnowledgeExplorer'
import { Results } from '../features/results/Results'
import type { Category, Scenario } from '../types/api'

type View = 'consult' | 'knowledge' | 'how'

function viewFromHash(): View {
  const hash = window.location.hash.replace('#/', '')
  return hash === 'knowledge' || hash === 'how' ? hash : 'consult'
}

export function App() {
  const consultation = useConsultation()
  const [view, setView] = useState<View>(viewFromHash)
  const [categories, setCategories] = useState<Category[]>([])
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [loadError, setLoadError] = useState<ApiError | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const onHash = () => setView(viewFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    let active = true
    Promise.all([api.categories(), api.scenarios()])
      .then(([c, s]) => {
        if (!active) return
        setCategories(c)
        setScenarios(s)
        setLoadError(null)
      })
      .catch((e: unknown) => active && setLoadError(e instanceof ApiError ? e : new ApiError('Unexpected error.', 0)))
    return () => {
      active = false
    }
  }, [attempt])

  const { state } = consultation
  const categoryTitle = categories.find((c) => c.id === state.category)?.title ?? ''

  const startScenario = (s: Scenario) => consultation.start(s.category, s.answers)

  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-10 focus:rounded focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <header className="border-b border-line bg-surface/80 backdrop-blur">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-4">
          <a
            href="#/"
            onClick={() => consultation.reset()}
            className="rounded-md"
            aria-label="AlgoRhythm home: start a new consultation"
          >
            <Wordmark />
          </a>
          <nav aria-label="Main">
            <ul className="flex gap-1 text-sm">
              {([
                ['consult', '#/', 'Consult'],
                ['knowledge', '#/knowledge', 'Knowledge base'],
                ['how', '#/how', 'How it works'],
              ] as const).map(([id, href, label]) => (
                <li key={id}>
                  <a
                    href={href}
                    aria-current={view === id ? 'page' : undefined}
                    className={`rounded-md px-3 py-1.5 ${view === id ? 'bg-primary-tint font-medium text-primary' : 'text-muted hover:text-ink'}`}
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>

      <main id="main" className="mx-auto max-w-5xl px-5 py-10">
        {view === 'knowledge' && <KnowledgeExplorer />}
        {view === 'how' && <HowItWorks />}
        {view === 'consult' && (
          <>
            {loadError && <ErrorBanner error={loadError} onRetry={() => setAttempt((a) => a + 1)} />}
            {!state.category && !loadError && (
              <Home categories={categories} scenarios={scenarios} onStart={consultation.start} onScenario={startScenario} />
            )}
            {state.category && state.phase === 'questions' && (
              <ConsultationStep consultation={consultation} categoryTitle={categoryTitle} />
            )}
            {state.category && state.phase === 'results' && <Results consultation={consultation} categoryTitle={categoryTitle} />}
          </>
        )}
      </main>

      <footer className="border-t border-line">
        <p className="mx-auto max-w-5xl px-5 py-6 text-xs text-muted">
          AlgoRhythm · Algorithm Selection Expert System. Recommendations are expert-system advice based on documented knowledge and
          provisional heuristics, not guarantees of performance.
        </p>
      </footer>
    </div>
  )
}
