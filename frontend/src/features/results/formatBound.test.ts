import { describe, expect, it } from 'vitest'
import { formatBound } from './formatBound'

describe('formatBound', () => {
  it('writes powers as superscripts', () => {
    expect(formatBound('O(n) / O(n^2) / O(n^2)')).toBe('O(n) / O(n²) / O(n²)')
    expect(formatBound('O(V^3)')).toBe('O(V³)')
  })

  it('shows a dash when there is no value', () => {
    expect(formatBound(undefined)).toBe('-')
  })
})
