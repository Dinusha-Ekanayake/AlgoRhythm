import type { CandidateResult, RecommendationResult, EvaluateResponse, Question } from '../types/api'

export function question(overrides: Partial<Question> = {}): Question {
  return {
    id: 'sort_order',
    step: 'order',
    prompt: 'How ordered is the data?',
    help: '',
    type: 'single',
    options: [
      { id: 'nearly_sorted', label: 'Mostly sorted', description: '', exclusive: false },
      { id: 'random', label: 'No particular order', description: '', exclusive: false },
    ],
    allow_unknown: true,
    unknown_label: 'Not sure',
    min: null,
    max: null,
    integer: false,
    unit: '',
    presets: [],
    why: 'Adaptive sorts exploit order.',
    asked_by: 'SORT-Q01',
    answer: null,
    ...overrides,
  }
}

export function candidate(overrides: Partial<CandidateResult> = {}): CandidateResult {
  return {
    id: 'timsort',
    name: 'Timsort',
    family: 'hybrid',
    variant: 'CPython list.sort',
    summary: 'Run-adaptive merge sort.',
    eligibility: 'compatible',
    out_of_scope: false,
    cf: 0.72,
    cf_label: 'strong support',
    reasons_for: [{ rule: 'SORT-S01', cf: 0.6, dimension: 'order', reason: 'Your data is mostly sorted.', evidence: ['sort_order'], context: [] }],
    reasons_against: [],
    evidence_clusters: [],
    exclusions: [],
    conditions: [],
    pipeline: [],
    notes: [],
    complexity: [{ case: 'worst', bound: 'O(n log n)', assumptions: 'proved' }],
    memory: 'O(n)',
    advantages: [],
    limitations: [],
    tradeoff: 'Great library sort.',
    complexity_summary: { kind: 'cases', best: 'O(n)', average: 'O(n log n)', worst: 'O(n log n)', space: 'O(n)', key: 'n = number of items' },
    comparison: { stable: 'Yes' },
    sources: ['CPY-LISTSORT'],
    ...overrides,
  }
}

export function result(overrides: Partial<RecommendationResult> = {}): RecommendationResult {
  return {
    status: 'recommendation',
    primary: ['timsort'],
    best: 'timsort',
    sole_compatible: false,
    compatible: [candidate(), candidate({ id: 'merge_sort', name: 'Merge sort', cf: 0.3, cf_label: 'weak support' })],
    conditional: [],
    excluded: [
      candidate({
        id: 'quicksort',
        name: 'Quicksort',
        eligibility: 'excluded',
        cf: null,
        cf_label: null,
        exclusions: [{ rule: 'SORT-E01', reason: 'Quicksort is not stable.' }],
      }),
    ],
    out_of_scope: [],
    conflicts: [],
    unsupported: [],
    general_notes: [],
    derived: [],
    comparison_columns: [{ key: 'stable', label: 'Stable' }],
    assumptions: [],
    answers: [{ question: 'sort_order', prompt: 'How ordered is the data?', step: 'order', display: 'Mostly sorted' }],
    assumed: [],
    trace: [{ cycle: 1, rule: 'SORT-E01', type: 'exclusion', salience: 80, matched: [], asserted: ['Excluded quicksort'] }],
    agenda: [],
    what_would_change: [],
    ...overrides,
  }
}

export function pendingResponse(questions: Question[]): EvaluateResponse {
  return {
    category: 'sorting',
    complete: false,
    steps: [
      { id: 'data', title: 'Your data', description: '' },
      { id: 'order', title: 'Existing order', description: '' },
    ],
    questions,
    pending: questions.filter((q) => q.answer === null).map((q) => q.id),
    ignored_answers: [],
    result: null,
  }
}

export function completeResponse(r: RecommendationResult = result()): EvaluateResponse {
  return { ...pendingResponse([question({ answer: 'nearly_sorted' })]), complete: true, pending: [], result: r }
}
