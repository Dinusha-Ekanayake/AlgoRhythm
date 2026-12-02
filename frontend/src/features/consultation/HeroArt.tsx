/** Home-page illustration: questions on the left lead to one recommended algorithm on the right. Uses theme colours. */
export function HeroArt() {
  const question = (y: number, width: number) => (
    <g key={y}>
      <rect x="8" y={y} width="150" height="44" rx="12" fill="var(--color-surface)" stroke="var(--color-line)" />
      <circle cx="30" cy={y + 22} r="7" fill="none" stroke="var(--color-primary)" strokeWidth="2" />
      <rect x="46" y={y + 15} width={width} height="6" rx="3" fill="var(--color-ink)" opacity="0.75" />
      <rect x="46" y={y + 26} width={width * 0.6} height="5" rx="2.5" fill="var(--color-muted)" opacity="0.5" />
    </g>
  )
  const bars = [18, 30, 42, 56, 70]
  return (
    <svg viewBox="0 0 380 250" role="img" aria-label="Your answers lead to a recommended algorithm" className="h-auto w-full">
      {/* faint network in the background */}
      <g stroke="var(--color-line)" strokeWidth="1.5">
        <line x1="200" y1="28" x2="250" y2="14" />
        <line x1="250" y1="14" x2="300" y2="30" />
        <line x1="200" y1="226" x2="262" y2="238" />
      </g>
      <g fill="var(--color-line)">
        <circle cx="200" cy="28" r="4" />
        <circle cx="250" cy="14" r="4" />
        <circle cx="300" cy="30" r="4" />
        <circle cx="200" cy="226" r="4" />
        <circle cx="262" cy="238" r="4" />
      </g>

      {question(30, 92)}
      {question(103, 76)}
      {question(176, 100)}

      {/* answers flow into the reasoning step */}
      <g fill="none" stroke="var(--color-primary)" strokeWidth="2" opacity="0.6">
        <path d="M158 52 C 185 52, 180 125, 200 125" />
        <path d="M158 125 L 200 125" />
        <path d="M158 198 C 185 198, 180 125, 200 125" />
      </g>
      <circle cx="206" cy="125" r="9" fill="var(--color-primary)" />
      <path d="M215 125 L 232 125" stroke="var(--color-primary)" strokeWidth="2" />

      {/* the recommendation */}
      <rect x="232" y="58" width="140" height="134" rx="16" fill="var(--color-surface)" stroke="var(--color-primary)" strokeWidth="2" />
      <circle cx="254" cy="80" r="10" fill="var(--color-ok)" />
      <path d="M249 80 l3.5 3.5 l6.5 -7" fill="none" stroke="var(--color-surface)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="272" y="74" width="80" height="7" rx="3.5" fill="var(--color-ink)" opacity="0.8" />
      {bars.map((h, i) => (
        <rect key={h} x={252 + i * 22} y={176 - h} width="14" height={h} rx="3" fill="var(--color-primary)" opacity={0.45 + i * 0.13} />
      ))}
    </svg>
  )
}
