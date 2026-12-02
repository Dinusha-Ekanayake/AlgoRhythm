import { ArrowDownUp, ArrowRight, BrainCircuit, Route } from 'lucide-react'
import type { Category, CategoryId } from '../../types/api'
import { HeroArt } from './HeroArt'

interface HomeProps {
  categories: Category[]
  onStart: (category: CategoryId) => void
}

const ICONS: Record<CategoryId, typeof ArrowDownUp> = {
  sorting: ArrowDownUp,
  searching: Route,
  machine_learning: BrainCircuit,
}

export function Home({ categories, onStart }: HomeProps) {
  return (
    <div className="space-y-14">
      <section aria-labelledby="home-heading" className="grid items-center gap-10 md:grid-cols-[1.2fr_1fr]">
        <div>
          <h1 id="home-heading" className="text-3xl font-semibold tracking-tight text-ink sm:text-4xl lg:text-5xl">
            Find the algorithm that fits.
          </h1>
          <p className="mt-4 text-base text-muted sm:text-lg">
            Answer a few simple questions about your problem. The system recommends the algorithm that fits and tells you why.
          </p>
        </div>
        <div className="mx-auto w-full max-w-sm md:max-w-none">
          <HeroArt />
        </div>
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
                  <span className="mt-auto inline-flex items-center gap-1 pt-5 text-sm font-semibold text-primary">
                    Get a recommendation <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      </section>
    </div>
  )
}
