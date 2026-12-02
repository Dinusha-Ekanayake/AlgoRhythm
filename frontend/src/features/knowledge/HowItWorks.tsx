import { ArrowDown, ArrowRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { KnowledgeOverview } from '../../types/api'

const COMPONENTS = [
  {
    title: 'User interface',
    where: 'The screens you click through (React)',
    text: 'Asks only the questions the rules need, in plain words, and shows the recommendation with its reasons. It holds no rules of its own.',
  },
  {
    title: 'Knowledge base',
    where: 'Rule modules and knowledge files, one per topic',
    text: 'What an experienced developer knows: when each algorithm works well or badly, written as IF ... THEN ... rules, plus facts about every algorithm (speed, memory, stability).',
  },
  {
    title: 'Inference engine',
    where: 'The Experta expert-system shell',
    text: 'Matches the rules against what it knows about your problem, decides which rule fires next, and keeps firing until nothing new can be concluded.',
  },
  {
    title: 'Working memory',
    where: 'Facts held during one session',
    text: 'Your answers, the facts worked out from them (for example "large list"), and every conclusion: ruled out, uncertain, scored.',
  },
  {
    title: 'Explanation facility',
    where: 'Results page and More details',
    text: 'Records every rule that fired so the system can say why it asked a question, why it recommends something and why it ruled other options out.',
  },
  {
    title: 'Knowledge acquisition',
    where: 'Knowledge base page',
    text: 'Lets an expert add new rules or switch built-in ones off without programming. Changes apply to the next finder.',
  },
]

const RULE_KINDS = [
  { kind: 'Check answers', type: 'validation', text: 'Spots answers that contradict each other or fall outside what the system covers.' },
  { kind: 'Work out facts', type: 'derivation', text: 'Turns answers into facts, for example 2,000 items becomes "a small-to-medium list".' },
  { kind: 'Rule out', type: 'exclusion', text: 'Removes algorithms that cannot work, for example a sort that swaps equal items when their order must stay.' },
  { kind: 'Mark uncertain', type: 'condition', text: 'When an essential answer is "Not sure", the algorithm is kept but marked as depending on it.' },
  { kind: 'Ask', type: 'question', text: 'Decides which questions are needed, including follow-ups such as the value range for whole numbers.' },
  { kind: 'Score', type: 'suitability', text: 'Adds or removes confidence based on your situation and preferences, each with a stated strength.' },
  { kind: 'Advise', type: 'explanation', text: 'Adds notes and preparation steps, such as "fill in empty cells first".' },
]

const EXAMPLE = [
  { what: 'You answer', detail: '"If two items are equal, must they keep their order?" Yes. "What are you sorting by?" Several fields.' },
  { what: 'Facts are added', detail: 'stability = required, key type = records. These sit in working memory.' },
  { what: 'Rules match', detail: 'SORT-E01 (IF stability required AND the algorithm is not stable THEN rule it out) matches quicksort, heapsort and selection sort.' },
  { what: 'Priorities decide the order', detail: 'Rule-out rules fire before scoring rules, so no preference can rescue an algorithm that cannot work.' },
  { what: 'Scoring rules fire', detail: 'SORT-S13 (you prefer the built-in sort) raises Timsort; the everyday-default rule gives safe choices a small head start.' },
  { what: 'The answer', detail: 'Timsort, with High confidence, the rules that fired, and merge sort as the alternative.' },
]

export function HowItWorks() {
  const [data, setData] = useState<KnowledgeOverview | null>(null)
  useEffect(() => {
    let active = true
    api
      .knowledge()
      .then((d) => active && setData(d))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [])
  const totalRules = data?.modules.reduce((n, m) => n + m.rules.length, 0)
  const totalAlgorithms = data?.modules.reduce((n, m) => n + m.algorithms.length, 0)

  return (
    <div className="max-w-4xl space-y-12">
      <header>
        <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-ink">How it works</h1>
        <p className="mt-3 text-base text-muted sm:text-lg">
          The Algorithm Selection Expert System is a rule-based expert system. It gives the advice an experienced developer would give about which algorithm to
          use, to people who do not know the algorithms themselves.
        </p>
        {data && (
          <dl className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              ['Topics', data.modules.length],
              ['Algorithms', totalAlgorithms],
              ['Rules', totalRules],
              ['Sources cited', data.sources.length],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl border border-line bg-surface px-4 py-3">
                <dt className="text-xs font-medium uppercase tracking-wide text-muted">{label}</dt>
                <dd className="mt-1 text-xl font-semibold text-ink sm:text-2xl">{value}</dd>
              </div>
            ))}
          </dl>
        )}
      </header>

      <Section title="1. Why an expert system?">
        <p>
          Choosing an algorithm needs expertise most people do not have: which sorts keep equal items in order, which searches need
          a sorted list, which models cope with empty cells. A human expert asks a few questions about your situation and applies
          rules of thumb they have learned. This system stores those rules and applies them the same way, explains every step, and is
          available whenever you need it.
        </p>
        <p>
          It shows the classic expert-system characteristics: a narrow domain (sorting, searching, machine learning), it leads the
          conversation by asking questions, it copes with incomplete answers, it offers alternatives, it states how sure it is, and it
          explains its reasoning.
        </p>
      </Section>

      <Section title="2. Architecture">
        <p>The system has the standard expert-system parts. The knowledge is kept separate from the reasoning, so experts can change what the system knows without changing how it reasons.</p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {COMPONENTS.map((c) => (
            <div key={c.title} className="rounded-xl border border-line bg-surface p-4">
              <p className="font-semibold text-ink">{c.title}</p>
              <p className="text-xs font-medium text-primary">{c.where}</p>
              <p className="mt-2 text-sm text-muted">{c.text}</p>
            </div>
          ))}
        </div>
        <div className="flex flex-col items-center gap-2 rounded-xl border border-line bg-surface p-4 text-sm text-ink sm:flex-row sm:justify-center">
          {['User interface', 'Inference engine (Experta)', 'Knowledge base'].map((b, i, all) => (
            <span key={b} className="flex flex-col items-center gap-2 sm:flex-row">
              <span className="rounded-lg bg-primary-tint px-3 py-2 font-medium text-primary">{b}</span>
              {i < all.length - 1 && (
                <>
                  <ArrowRight aria-hidden className="hidden size-4 text-muted sm:block" />
                  <ArrowDown aria-hidden className="size-4 text-muted sm:hidden" />
                </>
              )}
            </span>
          ))}
        </div>
      </Section>

      <Section title="3. The expert-system shell: Experta">
        <p>
          The inference engine is <strong>Experta</strong>, a Python expert-system shell modelled on CLIPS. It provides facts, IF ... THEN
          rules, pattern matching with the RETE algorithm, forward chaining and an agenda with priorities. The system adds its knowledge
          (the rules and algorithm facts) on top of the shell.
        </p>
        <p>
          Experta was chosen over CLIPS, Jess, Pyke and Prolog because it keeps the CLIPS style of rules while running inside the same
          Python program as the web service, which keeps the system to one process and makes it easy to test.
        </p>
      </Section>

      <Section title="4. How knowledge is represented">
        <p>
          <strong>Facts</strong> describe the current problem: your answers, facts worked out from them, and properties of each
          algorithm (for example <em>quicksort: stable = no</em>). <strong>Rules</strong> are IF ... THEN statements. For example:
        </p>
        <pre className="overflow-x-auto rounded-xl border border-line bg-page p-4 text-xs text-ink">{`SORT-E01  (rule out)
IF   equal items must keep their order
AND  the algorithm is not stable
THEN rule the algorithm out
     "Quicksort is not stable, but you require a stable sort."`}</pre>
        <p>Every rule has a kind, which decides what it does and when it runs:</p>
        <div className="overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full min-w-[520px] text-left text-sm">
            <thead className="border-b border-line bg-page text-muted">
              <tr>
                <th className="px-4 py-2 font-medium">Order</th>
                <th className="px-4 py-2 font-medium">Kind of rule</th>
                <th className="px-4 py-2 font-medium">What it does</th>
              </tr>
            </thead>
            <tbody>
              {RULE_KINDS.map((k, i) => (
                <tr key={k.type} className="border-b border-line align-top last:border-0">
                  <td className="px-4 py-2 text-muted">{i + 1}</td>
                  <td className="px-4 py-2 font-medium text-ink">
                    {k.kind}
                    <span className="block font-mono text-xs font-normal text-muted">{k.type}</span>
                  </td>
                  <td className="px-4 py-2 text-muted">{k.text}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title="5. Reasoning: forward chaining, step by step">
        <p>
          The system reasons forwards from what it knows to what follows. Each new fact can make further rules match, and the engine
          keeps going until no rule has anything new to add. Example:
        </p>
        <ol className="space-y-2">
          {EXAMPLE.map((e, i) => (
            <li key={e.what} className="flex gap-3 rounded-xl border border-line bg-surface p-3">
              <span className="grid size-7 shrink-0 place-items-center rounded-full bg-primary-tint text-sm font-semibold text-primary">{i + 1}</span>
              <span className="text-sm">
                <span className="font-semibold text-ink">{e.what}. </span>
                <span className="text-muted">{e.detail}</span>
              </span>
            </li>
          ))}
        </ol>
      </Section>

      <Section title="6. Forward or backward chaining?">
        <p>
          Rule-based expert systems reason in one of two directions. <strong>Backward chaining</strong> is goal-driven: it starts from a
          possible conclusion and works back to check whether its conditions hold, asking for any fact it is missing. MYCIN diagnosed
          infections this way, starting from a suspected organism. <strong>Forward chaining</strong> is data-driven: it starts from the
          facts it has and draws every conclusion that follows. XCON configured computers this way.
        </p>
        <p>
          This system uses forward chaining. You describe your situation, and it must judge every algorithm at once: rule out the ones
          that cannot work, rank the rest, and offer alternatives and reasons why the others were not chosen. Backward chaining would
          test one algorithm at a time, which suits confirming a single guess, not comparing many options.
        </p>
        <p>
          It still borrows one idea from backward chaining: it asks only the questions that some rule needs, and adds follow-up
          questions when an answer makes them relevant, rather than asking everything up front.
        </p>
      </Section>

      <Section title="7. Conflict resolution: which rule fires first">
        <p>
          Often several rules match at the same moment (the conflict set, which Experta keeps on its agenda). The engine fires the one
          with the highest priority, following the order in the table above: check answers, work out facts, rule out, mark uncertain,
          ask, score, advise. So an algorithm that cannot work is always removed before any preference is counted, and the final
          answer does not depend on the order in which rules were written.
        </p>
      </Section>

      <Section title="8. How sure is it? Confidence">
        <p>
          Every scoring rule has a strength between -1 and +1, chosen by the knowledge engineer and shown on the Knowledge base page.
          When a rule fires, its strength counts towards the algorithm's confidence. Several rules are combined so that agreeing
          evidence raises confidence without ever passing 1, and disagreeing evidence pulls it down.
        </p>
        <p>
          Two rules that rest on the same answer are not counted twice: only the stronger one counts. The final number is shown with a
          word: <strong>High</strong> (0.70 or more), <strong>Medium</strong> (0.40 or more), <strong>Low</strong> (0.15 or more) or{' '}
          <strong>Very low</strong>. Confidence compares options; it is not a guarantee of speed or accuracy.
        </p>
      </Section>

      <Section title="9. Incomplete information">
        <ul className="list-disc space-y-1 pl-5">
          <li>
            <strong>Not sure</strong> is always allowed. The system never treats it as yes or no: an algorithm that depends on that answer
            is shown as uncertain, with what it depends on.
          </li>
          <li>
            <strong>Assumptions</strong>: to keep questions short, rare details are not asked; the common answer is assumed and listed on
            the result.
          </li>
          <li>
            <strong>Follow-up questions</strong> are asked only when an answer makes them matter, for example memory only for very large
            lists.
          </li>
          <li>
            <strong>Always an answer</strong>: when answers do not separate the options, a small everyday-default rating picks the
            dependable choice; when nothing fits, the closest option is named with what it misses.
          </li>
        </ul>
      </Section>

      <Section title="10. Explanations">
        <ul className="list-disc space-y-1 pl-5">
          <li><strong>Why are you asking?</strong> under every question names the reason (and the rule) behind it.</li>
          <li><strong>Rules fired</strong> on the recommendation lists each rule that supported or counted against it.</li>
          <li><strong>Not suitable</strong> gives the rule that ruled each other algorithm out.</li>
          <li><strong>Alternative solutions</strong> lists the other valid options with their confidence.</li>
          <li>
            <strong>More details</strong> shows a comparison table, what answer would change the recommendation (worked out by re-running
            the engine), your answers, and every rule applied, in order.
          </li>
        </ul>
      </Section>

      <Section title="11. Changing the knowledge">
        <p>
          On the Knowledge base page an expert can add a rule (IF these answers THEN recommend more, recommend less, rule out or add
          advice, FOR these algorithms) or switch a built-in rule off. New rules are checked before they are saved, become real rules in
          the engine, and show up in explanations like the built-in ones. Rules that ask questions or check answers cannot be switched
          off, so a session always works.
        </p>
        <p>
          Built-in rules cite their sources (textbooks, papers and official documentation). Rules of thumb that have not yet been
          reviewed by an expert are marked <em>provisional</em>.
        </p>
      </Section>
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3 text-ink">
      <h2 className="text-xl font-semibold text-ink">{title}</h2>
      <div className="space-y-3 leading-relaxed text-muted [&_strong]:text-ink">{children}</div>
    </section>
  )
}
