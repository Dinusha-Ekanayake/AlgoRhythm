/** Application wordmark. The symbol is the app icon (same drawing as public/favicon.svg). */
export function Wordmark() {
  return (
    <span className="flex items-center gap-2.5">
      <svg aria-hidden viewBox="0 0 32 32" className="size-8">
        <rect width="32" height="32" rx="8" fill="#4F46E5" />
        <path
          d="M8 22 L16 10 L24 22 M16 10 L16 6 M12 16 H20"
          stroke="#fff"
          strokeWidth="2.6"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span className="leading-tight">
        <span className="block text-base font-semibold tracking-tight text-ink sm:text-lg">
          Algorithm Selection <span className="text-primary">Expert System</span>
        </span>
        <span className="block text-xs text-muted">Find the algorithm that fits</span>
      </span>
    </span>
  )
}
