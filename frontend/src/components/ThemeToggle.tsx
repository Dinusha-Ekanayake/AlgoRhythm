import { Monitor, Moon, Sun } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { readThemeChoice, saveThemeChoice, watchSystemTheme, type ThemeChoice } from '../theme/theme'

const OPTIONS: { id: ThemeChoice; label: string; Icon: typeof Sun }[] = [
  { id: 'light', label: 'Light', Icon: Sun },
  { id: 'dark', label: 'Dark', Icon: Moon },
  { id: 'system', label: 'System', Icon: Monitor },
]

export function ThemeToggle() {
  const [choice, setChoice] = useState<ThemeChoice>(readThemeChoice)
  const current = useRef(choice)

  useEffect(() => watchSystemTheme(() => current.current), [])

  const choose = (next: ThemeChoice) => {
    current.current = next
    setChoice(next)
    saveThemeChoice(next)
  }

  return (
    <div role="radiogroup" aria-label="Colour theme" className="flex rounded-lg border border-line bg-surface p-0.5">
      {OPTIONS.map(({ id, label, Icon }) => (
        <button
          key={id}
          type="button"
          role="radio"
          aria-checked={choice === id}
          title={`${label} theme`}
          onClick={() => choose(id)}
          className={`grid size-7 place-items-center rounded-md ${
            choice === id ? 'bg-primary-tint text-primary' : 'text-muted hover:text-ink'
          }`}
        >
          <Icon aria-hidden className="size-4" />
          <span className="sr-only">{label}</span>
        </button>
      ))}
    </div>
  )
}
