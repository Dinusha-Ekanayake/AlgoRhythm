/** Plain word for a confidence value, matching the bands used by the knowledge base. */
export function confidenceWord(cf: number | null): string {
  if (cf === null) return 'Not rated'
  if (cf >= 0.7) return 'High'
  if (cf >= 0.4) return 'Medium'
  if (cf >= 0.15) return 'Low'
  return 'Very low'
}
