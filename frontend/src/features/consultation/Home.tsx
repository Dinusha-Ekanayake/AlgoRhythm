import { ArrowDownUp, ArrowRight, BrainCircuit, FlaskConical, Route } from 'lucide-react'
import type { Category, CategoryId, Scenario } from '../../types/api'

interface HomeProps {
  categories: Category[]
  scenarios: Scenario[]
  onStart: (category: CategoryId) => void
  onScenario: (scenario: Scenario) => void
}

const ICONS: Record<CategoryId, typeof ArrowDownUp> = {
  sorting: ArrowDownUp,
  searching: Route,
  machine_learning: BrainCircuit,
}

export function Home({ categories, scenarios, onStart, onScenario }: HomeProps) {
  return (
    <div className="space-y-14">
      <section aria-labelledby="home-heading" className="max-w-2xl">
        <h1 id="home-heading" className="text-4xl font-semibold tracking-tight text-ink sm:text-5xl">
          Find the algorithm that fits.
        </h1>
        <p className="mt-4 text-lg text-muted">
          Describe your problem the way you would to an experienced developer. AlgoRhythm asks what matters, rules out what
          cannot work, and explains every recommendation, including what it is unsure about.
        </p>
      </section>

      <section aria-labelledby="choose-heading">
        <h2 id="choose-heading" className="text-sm font-semibold uppercase tracking-wide text-muted">
          What do you need to do?
        </h2>
        <ul className="mt-4 grid gap-4 md:grid-cols-3">
          {categories.map((c) => {
            const Icon = ICONS[c.id]
            return (
              <li key={c.id}>
                <button
                  type="button"
                  onClick={() => onStart(c.id)}
                  className="group flex h-full w-full flex-col rounded-2xl border border-line bg-surface p-6 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-primary/60 hover:shadow-md"
                >
                  <span className="grid size-11 place-items-center rounded-xl bg-primary-tint text-primary">
                    <Icon aria-hidden className="size-5" />
                  </span>
                  <span className="mt-5 text-xl font-semibold text-ink">{c.title}</span>
                  <span className="mt-1 text-muted">{c.description}</span>
                  <span className="mt-3 text-sm text-muted">{c.scope_note.split('.')[0]}.</span>
                  <span className="mt-auto inline-flex items-center gap-1 pt-5 text-sm font-semibold text-primary">
                    Start consultation <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      </section>

      {scenarios.length > 0 && (
        <section aria-labelledby="scenario-heading">
          <div className="flex items-center gap-2">
            <FlaskConical aria-hidden className="size-4 text-muted" />
            <h2 id="scenario-heading" className="text-sm font-semibold uppercase tracking-wide text-muted">
              Demonstration scenarios
            </h2>
          </div>
          <p className="mt-1 max-w-3xl text-sm text-muted">
            Fictional presets inspired by local student projects and small organisations. They are not verified real cases;
            each loads a complete set of answers that you can then edit.
          </p>
          <ul className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {scenarios.map((s) => (
              <li key={s.id}>
                <button
                  type="button"
                  onClick={() => onScenario(s)}
                  className="flex h-full w-full flex-col rounded-xl border border-line bg-surface p-4 text-left hover:border-primary/60"
                >
                  <span className="text-xs font-medium text-primary">{categories.find((c) => c.id === s.category)?.title}</span>
                  <span className="mt-1 font-medium text-ink">{s.title}</span>
                  <span className="mt-1 line-clamp-3 text-sm text-muted">{s.context}</span>
                  <span className="mt-2 text-xs text-muted">Shows: {s.demonstrates.join(' · ')}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
