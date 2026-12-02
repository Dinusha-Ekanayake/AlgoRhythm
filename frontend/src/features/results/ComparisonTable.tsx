import { StatusTag } from '../../components/StatusTag'
import { formatBound } from './formatBound'
import type { CandidateResult } from '../../types/api'

interface ComparisonTableProps {
  candidates: CandidateResult[]
  columns: { key: string; label: string }[]
}

/** Category-specific comparison: columns come from the knowledge module. */
export function ComparisonTable({ candidates, columns }: ComparisonTableProps) {
  if (candidates.length === 0) return null
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-surface">
      <table className="w-full min-w-[640px] text-left text-sm">
        <caption className="sr-only">Comparison of compatible and conditional candidates</caption>
        <thead className="border-b border-line bg-page text-muted">
          <tr>
            <th scope="col" className="px-4 py-2 font-medium">Algorithm</th>
            <th scope="col" className="px-4 py-2 font-medium">Status</th>
            <th scope="col" className="px-4 py-2 font-medium">Confidence</th>
            {columns.map((c) => (
              <th key={c.key} scope="col" className="px-4 py-2 font-medium">
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {candidates.map((c) => (
            <tr key={c.id} className="border-b border-line last:border-0">
              <th scope="row" className="px-4 py-2 font-medium text-ink">{c.name}</th>
              <td className="px-4 py-2"><StatusTag eligibility={c.eligibility} /></td>
              <td className="px-4 py-2 font-mono text-ink">{c.cf === null ? '-' : c.cf.toFixed(2)}</td>
              {columns.map((col) => (
                <td key={col.key} className="px-4 py-2 text-muted">
                  {formatBound(c.comparison[col.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
