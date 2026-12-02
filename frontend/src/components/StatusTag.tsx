import { CheckCircle2, CircleDashed, XCircle } from 'lucide-react'
import type { Eligibility } from '../types/api'

const STYLES: Record<Eligibility, { label: string; className: string; Icon: typeof CheckCircle2 }> = {
  compatible: { label: 'Compatible', className: 'text-ok bg-ok-tint border-ok/25', Icon: CheckCircle2 },
  conditional: { label: 'Conditional', className: 'text-warn bg-warn-tint border-warn/25', Icon: CircleDashed },
  excluded: { label: 'Excluded', className: 'text-bad bg-bad-tint border-bad/25', Icon: XCircle },
}

/** Eligibility shown with an icon and a word, never by colour alone. */
export function StatusTag({ eligibility }: { eligibility: Eligibility }) {
  const { label, className, Icon } = STYLES[eligibility]
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${className}`}>
      <Icon aria-hidden className="size-3.5" />
      {label}
    </span>
  )
}

export function CfBadge({ cf, label }: { cf: number | null; label: string | null }) {
  if (cf === null || label === null) return null
  return (
    <span className="inline-flex items-baseline gap-1.5 text-sm text-muted">
      <span className="text-ink">Confidence <span className="font-mono">{cf >= 0 ? '+' : ''}{cf.toFixed(2)}</span></span>
      <span>{label}</span>
    </span>
  )
}
