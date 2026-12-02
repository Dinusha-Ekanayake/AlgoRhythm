/**
 * Faint decorative background: a network of points (search) in the top-right corner and rising bars (sorting)
 * in the bottom-left. Fixed behind the content, ignored by screen readers and never blocks clicks.
 */
export function BackgroundArt() {
  const nodes: [number, number][] = [
    [40, 60], [140, 30], [230, 110], [120, 150], [300, 40], [340, 170], [210, 230], [380, 260], [280, 320],
  ]
  const links: [number, number][] = [
    [0, 1], [1, 2], [0, 3], [3, 2], [1, 4], [2, 5], [4, 5], [3, 6], [6, 5], [5, 7], [6, 8], [7, 8],
  ]
  const bars = [40, 70, 95, 130, 160, 200, 235, 270]
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <svg className="absolute -right-10 -top-6 w-[26rem] max-w-[70vw] opacity-[0.07]" viewBox="0 0 420 360">
        <g stroke="var(--color-primary)" strokeWidth="2">
          {links.map(([a, b]) => (
            <line key={`${a}-${b}`} x1={nodes[a][0]} y1={nodes[a][1]} x2={nodes[b][0]} y2={nodes[b][1]} />
          ))}
        </g>
        <g fill="var(--color-primary)">
          {nodes.map(([x, y]) => (
            <circle key={`${x}-${y}`} cx={x} cy={y} r="9" />
          ))}
        </g>
      </svg>
      <svg className="absolute -bottom-4 -left-6 w-[15rem] max-w-[45vw] opacity-[0.045]" viewBox="0 0 360 300">
        <g fill="var(--color-primary)">
          {bars.map((h, i) => (
            <rect key={h} x={10 + i * 43} y={290 - h} width="30" height={h} rx="6" />
          ))}
        </g>
      </svg>
    </div>
  )
}
