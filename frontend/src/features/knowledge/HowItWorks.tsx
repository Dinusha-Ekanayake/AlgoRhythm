const PARTS = [
  { title: 'Questions', text: 'You describe your situation in everyday words. The system only asks what matters for your answers so far.' },
  { title: 'Knowledge base', text: 'Rules about when each algorithm works well or badly, written from textbooks, official documentation and practical experience.' },
  { title: 'Reasoning', text: 'The rules are applied to your answers to rule out what cannot work and rank what is left, with reasons.' },
]

const STEPS = [
  'You answer a few questions about your problem.',
  'The system works out facts from your answers (for example, "small list" or "costs can be negative").',
  'It rules out algorithms that cannot work in your situation.',
  'It ranks the rest, recommends the best fit and explains why.',
]

export function HowItWorks() {
  return (
    <div className="max-w-3xl space-y-10">
      <header>
        <h1 className="text-3xl font-semibold tracking-tight text-ink">How it works</h1>
        <p className="mt-3 text-muted">
          AlgoRhythm is an expert system: it gives the kind of advice an experienced developer would, without you needing to know the
          algorithms yourself.
        </p>
      </header>

      <section aria-labelledby="parts-heading">
        <h2 id="parts-heading" className="text-lg font-semibold text-ink">Three parts</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-3">
          {PARTS.map((p) => (
            <div key={p.title} className="rounded-xl border border-line bg-surface p-4">
              <p className="font-semibold text-ink">{p.title}</p>
              <p className="mt-1 text-sm text-muted">{p.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section aria-labelledby="steps-heading">
        <h2 id="steps-heading" className="text-lg font-semibold text-ink">A consultation, step by step</h2>
        <ol className="mt-3 space-y-2">
          {STEPS.map((s, i) => (
            <li key={s} className="flex gap-3">
              <span className="grid size-6 shrink-0 place-items-center rounded-full bg-primary-tint text-sm font-semibold text-primary">{i + 1}</span>
              <span className="text-ink">{s}</span>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="confidence-heading">
        <h2 id="confidence-heading" className="text-lg font-semibold text-ink">What the confidence number means</h2>
        <p className="mt-2 text-muted">
          It shows how strongly your answers support an option, from -1 (against) to +1 (strongly for). It is a guide for comparing
          options, not a guarantee. If you answer "Not sure", the system never guesses: options that depend on that answer are shown
          as uncertain.
        </p>
      </section>
    </div>
  )
}
