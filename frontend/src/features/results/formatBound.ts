const SUPERSCRIPT: Record<string, string> = { '2': '²', '3': '³' }

/** Shows complexity text the way textbooks write it: O(n^2) becomes O(n²). */
export function formatBound(text: string | undefined): string {
  if (!text) return '-'
  return text.replace(/\^([23])/g, (_, d: string) => SUPERSCRIPT[d])
}
