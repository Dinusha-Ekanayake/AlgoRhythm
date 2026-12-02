/** AlgoRhythm wordmark with a simple branching-path symbol. */
export function Wordmark() {
  return (
    <span className="flex items-center gap-2.5">
      <svg aria-hidden viewBox="0 0 32 32" className="size-8">
        <rect width="32" height="32" rx="8" fill="#4F46E5" />
        <path
          d="M9 23 V17 a4 4 0 0 1 4-4 h6 a4 4 0 0 0 4-4 V8 M13 13 V9"
          stroke="#fff"
          strokeWidth="2.4"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="9" cy="23.5" r="2" fill="#fff" />
        <circle cx="23" cy="8" r="2" fill="#fff" />
        <circle cx="13" cy="8.5" r="2" fill="#C7D2FE" />
      </svg>
      <span className="leading-tight">
        <span className="block text-lg font-semibold tracking-tight text-ink">
          Algo<span className="text-primary">Rhythm</span>
        </span>
        <span className="block text-xs text-muted">Algorithm Selection Expert System</span>
      </span>
    </span>
  )
}
