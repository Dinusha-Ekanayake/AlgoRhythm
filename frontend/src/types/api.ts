// Types mirroring the FastAPI response contracts (backend/app/services).

export type CategoryId = 'sorting' | 'searching' | 'machine_learning'

export type RangeValue = { min: number; max: number }
export type AnswerValue = string | number | string[] | RangeValue
export type Answers = Record<string, AnswerValue>

export const UNKNOWN = 'unknown'

export interface Option {
  id: string
  label: string
  description: string
  exclusive: boolean
}

export interface Question {
  id: string
  step: string
  prompt: string
  help: string
  type: 'single' | 'multi' | 'count' | 'range'
  options: Option[]
  allow_unknown: boolean
  unknown_label: string
  min: number | null
  max: number | null
  integer: boolean
  unit: string
  presets: { label: string; description?: string; value: number }[]
  why: string
  asked_by: string
  answer: AnswerValue | null
}

export interface Step {
  id: string
  title: string
  description: string
}

export interface SupportReason {
  rule: string
  cf: number
  dimension: string
  reason: string
  evidence: string[]
  context: string[]
}

export interface RuleReason {
  rule: string
  reason: string
  evidence?: string[]
  question?: string
}

export interface EvidenceCluster {
  dimensions: string[]
  evidence: string[]
  cf: number
  kept: SupportReason[]
  discarded: SupportReason[]
}

export type Eligibility = 'compatible' | 'conditional' | 'excluded'

export interface CandidateResult {
  id: string
  name: string
  family: string
  variant: string
  summary: string
  eligibility: Eligibility
  out_of_scope: boolean
  cf: number | null
  cf_label: string | null
  reasons_for: SupportReason[]
  reasons_against: SupportReason[]
  evidence_clusters: EvidenceCluster[]
  exclusions: RuleReason[]
  conditions: RuleReason[]
  pipeline: { rule: string; step: string }[]
  notes: string[]
  complexity: { case: string; bound: string; assumptions: string }[]
  memory: string
  advantages: string[]
  limitations: string[]
  tradeoff: string
  comparison: Record<string, string>
  sources: string[]
  complexity_summary: ComplexitySummary
}

/** Brief complexity: best/average/worst/space for algorithms, training/prediction/space for models. */
export type ComplexitySummary =
  | { kind: 'cases'; best: string; average: string; worst: string; space: string; key: string }
  | { kind: 'model'; training: string; prediction: string; space: string; key: string }
  | Record<string, never>

export type ResultStatus =
  | 'recommendation'
  | 'only_option'
  | 'tie'
  | 'insufficient_evidence'
  | 'conditional_only'
  | 'no_candidate'
  | 'conflict'
  | 'unsupported'

export interface TraceEntry {
  cycle: number
  rule: string
  type: string
  salience: number
  matched: string[]
  asserted: string[]
}

export interface AgendaSnapshot {
  cycle: number
  size: number
  selected: string | null
  members: { rule: string; type: string; salience: number; count: number }[]
}

export interface ChangeEffect {
  question: string
  prompt: string
  current: string | null
  alternative: string
  effect: string
}

export interface RecommendationResult {
  status: ResultStatus
  primary: string[]
  /** The one option the page leads with (null for contradictions and out-of-scope requests). */
  best: string | null
  sole_compatible: boolean
  compatible: CandidateResult[]
  conditional: CandidateResult[]
  excluded: CandidateResult[]
  out_of_scope: { id: string; name: string }[]
  conflicts: { rule: string; reason: string; relax: string[] }[]
  unsupported: { rule: string; reason: string; next_steps: string[]; advice: Advice | null }[]
  general_notes: string[]
  derived: { name: string; value: unknown; cf: number; evidence: string[]; rule: string }[]
  comparison_columns: ComparisonColumn[]
  assumptions: { question: string; prompt: string; step: string }[]
  answers: { question: string; prompt: string; step: string; display: string }[]
  /** Answers the system assumed instead of asking. */
  assumed: { question: string; note: string }[]
  trace: TraceEntry[]
  agenda: AgendaSnapshot[]
  what_would_change: ChangeEffect[]
}

export interface EvaluateResponse {
  category: CategoryId
  complete: boolean
  steps: Step[]
  questions: Question[]
  pending: string[]
  ignored_answers: string[]
  result: RecommendationResult | null
}

export interface Category {
  id: CategoryId
  title: string
  description: string
  scope_note: string
}

export interface RuleMeta {
  id: string
  type: string
  salience: number
  conditions: string
  conclusion: string
  explanation: string
  sources: string[]
  status: 'sourced' | 'provisional' | 'expert_reviewed' | 'user_defined'
  weight: number | null
  dimension: string | null
  gates: string[]
  /** False when the rule has been switched off in the knowledge-base editor. */
  enabled: boolean
  /** Whether this built-in rule may be switched off. */
  switchable: boolean
  /** Added through the knowledge-base editor. */
  user: boolean
  spec?: UserRuleIn & { id: string }
}

export type RuleAction = 'support' | 'penalise' | 'exclude' | 'note'
export type ConditionOperator = 'is' | 'includes' | 'at_least' | 'at_most'

export interface RuleCondition {
  question: string
  operator: ConditionOperator
  value: string | number
}

export interface UserRuleIn {
  title: string
  conditions: RuleCondition[]
  action: RuleAction
  candidates: string[]
  strength: number
  explanation: string
}

export interface EditorQuestion {
  id: string
  prompt: string
  type: 'single' | 'multi' | 'count'
  allow_unknown: boolean
  unknown_label: string
  options: { id: string; label: string }[]
}

export interface ModuleKnowledge {
  id: CategoryId
  title: string
  description: string
  scope_note: string
  algorithms: {
    id: string
    name: string
    family: string
    variant: string
    summary: string
    properties: Record<string, unknown>
    complexity: { case: string; bound: string; assumptions: string }[]
    memory: string
    advantages: string[]
    limitations: string[]
    tradeoff: string
    sources: string[]
  }[]
  heuristics: { id: string; value: number; status: string; source: string; note: string }[]
  rules: RuleMeta[]
  rule_counts: Record<string, number>
  editor: { actions: RuleAction[]; questions: EditorQuestion[] }
}

export interface Source {
  id: string
  kind: string
  citation: string
  url?: string
  used_for: string
}

export interface KnowledgeOverview {
  salience: Record<string, number>
  rule_types: string[]
  modules: ModuleKnowledge[]
  sources: Source[]
}

export interface ComparisonColumn {
  key: string
  label: string
}

export interface Advice {
  name: string
  why: string
  also: string
  confidence: number
}
