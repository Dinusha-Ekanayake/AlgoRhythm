import { AlertTriangle, RotateCw } from 'lucide-react'
import type { ApiError } from '../api/client'

interface ErrorBannerProps {
  error: ApiError
  onRetry?: () => void
}

export function ErrorBanner({ error, onRetry }: ErrorBannerProps) {
  const retryable = error.status === 0 || error.status >= 500
  return (
    <div role="alert" className="flex items-start gap-3 rounded-lg border border-bad/30 bg-bad-tint px-4 py-3 text-sm text-ink">
      <AlertTriangle aria-hidden className="mt-0.5 size-4 shrink-0 text-bad" />
      <div className="flex-1">
        <p className="font-medium">{error.message}</p>
        {error.issues.length > 0 && (
          <ul className="mt-1 list-disc pl-5 text-muted">
            {error.issues.map((i) => (
              <li key={i.question}>{i.message}</li>
            ))}
          </ul>
        )}
        <p className="mt-1 text-muted">Your answers have been kept.</p>
      </div>
      {retryable && onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-1 rounded-md border border-line bg-surface px-2.5 py-1 font-medium hover:border-primary/60"
        >
          <RotateCw aria-hidden className="size-3.5" /> Retry
        </button>
      )}
    </div>
  )
}
