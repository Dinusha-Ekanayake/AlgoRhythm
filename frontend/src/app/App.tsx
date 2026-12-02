import { ArrowLeft } from 'lucide-react'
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
import type { Category } from '../types/api'

type View = 'consult' | 'knowledge' | 'how'

function viewFromHash(): View {
  const hash = window.location.hash.replace('#/', '')
  return hash === 'knowledge' || hash === 'how' ? hash : 'consult'
}

export function App() {
  const consultation = useConsultation()
  const [view, setView] = useState<View>(viewFromHash)
  const [categories, setCategories] = useState<Category[]>([])
  const [loadError, setLoadError] = useState<ApiError | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const onHash = () => setView(viewFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    let active = true
    api
      .categories()
      .then((c) => {
        if (!active) return
        setCategories(c)
        setLoadError(null)
      })
      .catch((e: unknown) => active && setLoadError(e instanceof ApiError ? e : new ApiError('Unexpected error.', 0)))
    return () => {
      active = false
    }
  }, [attempt])

  const { state } = consultation

  // One back button at the top of every page except the home page (the app window has no browser toolbar).
  const goHome = () => {
    window.location.assign('#/')
  }
  const backTarget: { label: string; go: () => void } | null =
    view !== 'consult'
      ? { label: 'Back', go: () => (window.history.length > 1 ? window.history.back() : goHome()) }
      : state.category && state.phase === 'results'
        ? { label: 'Back to questions', go: consultation.back }
        : state.category && state.history.length > 0
          ? { label: 'Back', go: consultation.back }
          : state.category
            ? { label: 'All categories', go: consultation.reset }
            : null
  const categoryTitle = categories.find((c) => c.id === state.category)?.title ?? ''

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
            aria-label="AlgoRhythm home: start again"
          >
            <Wordmark />
          </a>
          <div className="flex flex-wrap items-center gap-3">
            <nav aria-label="Main">
              <ul className="flex flex-wrap gap-x-0.5 gap-y-1 text-[0.8125rem] sm:gap-x-1 sm:text-sm">
                {([
                  ['consult', '#/', 'Find an algorithm'],
                  ['knowledge', '#/knowledge', 'Knowledge base'],
                  ['how', '#/how', 'How it works'],
                ] as const).map(([id, href, label]) => (
                  <li key={id}>
                    <a
                      href={href}
                      aria-current={view === id ? 'page' : undefined}
                      className={`whitespace-nowrap rounded-md px-2 py-1.5 sm:px-3 ${view === id ? 'bg-primary-tint font-medium text-primary' : 'text-muted hover:text-ink'}`}
                    >
                      {label}
                    </a>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </div>
      </header>

      <main id="main" className="mx-auto max-w-5xl px-5 py-10">
        {backTarget && (
          <button
            type="button"
            onClick={backTarget.go}
            disabled={state.loading}
            className="mb-6 inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-sm font-medium text-ink shadow-sm hover:border-primary/60 hover:text-primary disabled:opacity-50"
          >
            <ArrowLeft aria-hidden className="size-4" /> {backTarget.label}
          </button>
        )}
        {view === 'knowledge' && <KnowledgeExplorer />}
        {view === 'how' && <HowItWorks />}
        {view === 'consult' && (
          <>
            {loadError && <ErrorBanner error={loadError} onRetry={() => setAttempt((a) => a + 1)} />}
            {!state.category && !loadError && (
              <Home categories={categories} onStart={consultation.start} />
            )}
            {state.category && state.phase === 'questions' && (
              <ConsultationStep consultation={consultation} categoryTitle={categoryTitle} />
            )}
            {state.category && state.phase === 'results' && <Results consultation={consultation} categoryTitle={categoryTitle} />}
          </>
        )}
      </main>

    </div>
  )
}
