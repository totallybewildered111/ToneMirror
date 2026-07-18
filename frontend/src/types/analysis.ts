/** Scene types */
export type Scene =
  | 'private_chat'
  | 'workplace'
  | 'public_post'
  | 'customer_service'
  | 'complaint'
  | 'academic'
  | 'general'

/** Audience types */
export type Audience =
  | 'specific_person'
  | 'colleague'
  | 'manager'
  | 'subordinate'
  | 'friend'
  | 'partner'
  | 'general_public'
  | 'unknown'

/** Relationship types */
export type Relationship =
  | 'close'
  | 'equal'
  | 'power_higher'
  | 'power_lower'
  | 'unfamiliar'
  | 'unknown'

/** Chinese label maps — aligned with backend SCENE_LABELS, AUDIENCE_LABELS, RELATIONSHIP_LABELS */
export const sceneLabels: Record<Scene, string> = {
  private_chat: '私聊',
  workplace: '职场',
  public_post: '公开发布',
  customer_service: '客服',
  complaint: '投诉',
  academic: '学术',
  general: '通用',
}

export const audienceLabels: Record<Audience, string> = {
  specific_person: '特定个人',
  colleague: '同事',
  manager: '上级',
  subordinate: '下属',
  friend: '朋友',
  partner: '伴侣',
  general_public: '公众',
  unknown: '未知',
}

export const relationshipLabels: Record<Relationship, string> = {
  close: '亲密',
  equal: '平等',
  power_higher: '对方权力更高',
  power_lower: '对方权力更低',
  unfamiliar: '不熟悉',
  unknown: '未知',
}

/** Analysis request */
export interface AnalysisRequest {
  text: string
  scene: Scene
  audience: Audience
  relationship: Relationship
  preserve_emotion: boolean
  preserve_style: boolean
  include_rewrites?: boolean
}

/** Source mode for analysis results */
export type SourceMode = 'mock' | 'llm' | 'hybrid' | 'fallback'

/** Source mode labels */
export const sourceModeLabels: Record<SourceMode, string> = {
  mock: '演示模式',
  llm: '模型分析',
  hybrid: '混合分析',
  fallback: '降级结果',
}

/** Source mode descriptions */
export const sourceModeDescriptions: Record<SourceMode, string> = {
  mock: '当前使用预设演示数据进行分析，未调用真实模型',
  llm: '已调用大语言模型进行真实分析',
  hybrid: '结合本地规则引擎和大语言模型的综合分析',
  fallback: '模型调用失败，已自动降级到演示模式',
}

/** Emotion result */
export interface EmotionResult {
  primary: string
  secondary: string | null
  intensity: number
  tone: string
}

/** Tendency dimension result */
export interface TendencyResult {
  fact_inference: number
  behavior_personality: number
  individual_group: number
  cooperation_conflict: number
  specific_abstract: number
  solution_venting: number
  open_judgment: number
}

/** Risk item */
export interface RiskItem {
  id: string
  type: string
  label: string
  span: string
  start: number
  end: number
  severity: number
  confidence: number
  explanation: string
  possible_effect: string
  recommended_tools: string[]
  source: 'rule' | 'llm' | 'both'
}

/** Audience reaction */
export interface AudienceReaction {
  audience: string
  reaction: string
  likelihood: 'low' | 'medium' | 'high'
}

/** Recommended tool (global) */
export interface RecommendedTool {
  tool: string
  label: string
  description: string
}

/** Full analysis result */
export interface AnalysisResult {
  analysis_id: string
  source_mode: SourceMode
  risk_level: 'low' | 'moderate' | 'high' | 'critical'
  risk_score: number
  confidence: number
  summary: string
  core_intent: string
  core_facts: string[]
  user_position: string
  emotion: EmotionResult
  tendencies: TendencyResult
  risk_items: RiskItem[]
  audience_reactions: AudienceReaction[]
  conflict_path: string[]
  recommended_tools: RecommendedTool[]
  warnings: string[]
  execution: {
    request_id: string
    configured_mode: string
    active_mode: string
    source_mode: string
    model: string | null
    fallback_used: boolean
    fallback_reason: string | null
    llm_calls: Record<string, number>
    duration_ms: number
  }
  speech_act: {
    primary_type: string
    secondary_types: string[]
    confidence: number | null
    is_quote: boolean
    is_critical_quote: boolean
    is_satire: boolean | null
    is_reporting: boolean
    is_direct_endorsement: boolean | null
    explanation: string
  }
  mention_use: { mode: string; confidence: number | null; explanation: string }
  entities: Array<{
    entity: string; entity_type: string; span: string; start: number; end: number
    stance: string; relation: string; confidence: number | null; explanation: string
  }>
  pragmatic_analysis: { risk_level: string; score: number | null; summary: string; items: RiskItem[] }
  harmful_content_analysis: {
    risk_level: string; score: number | null; summary: string
    items: Array<{
      type: string; label: string; span: string; start: number; end: number
      severity: number; confidence: number | null; explanation: string
      contextual_dependency: string; likely_interpretation: string
    }>
  }
  factuality_analysis: {
    contains_verifiable_claims: boolean
    claims: Array<{ claim: string; claim_type: string; verifiability: string; requires_external_verification: boolean; confidence: number | null }>
    fact_check_required: boolean
    fact_check: { status: string; evidence_summary: string | null; sources: Array<Record<string, unknown>>; checked_at: string | null; may_be_outdated: boolean; uncertainty: string | null }
    summary: string
  }
  distribution_analysis: {
    private_chat_risk: number; workplace_risk: number; public_post_risk: number
    screenshot_risk: number; platform_moderation_risk: number; reputation_risk: number
    summary: string; conflict_path: string[]
  }
  analysis_reliability: { level: string; context_sufficiency: string; note: string }
  overall_summary: string
  uncertainty_notes: string[]
}

/** Rewrite request — mode is optional since rewrite_all returns all 3 modes */
export interface RewriteRequest {
  text: string
  analysis_result: AnalysisResult
  mode?: 'preserve' | 'balanced' | 'public'
}

/** Rewrite change */
export interface RewriteChange {
  original: string
  replacement: string
  reason: string
}

/** Rewrite quality */
export interface RewriteQuality {
  semantic_preservation: number
  stance_preservation: number
  emotion_preservation: number
  risk_reduction: number
  naturalness: number
  over_sanitization: number
}

/** Rewrite result (one mode) */
export interface RewriteResult {
  mode: 'preserve' | 'balanced' | 'public'
  label: string
  text: string
  changes: RewriteChange[]
  quality: RewriteQuality
  warnings: string[]
  changed: boolean
}

/** All rewrites */
export interface RewriteAllResult {
  rewrites: RewriteResult[]
}

/** Transform request */
export interface TransformRequest {
  text: string
  tool: string
  span: string
  start: number
  end: number
}

/** Transform result */
export interface TransformResult {
  original_text: string
  transformed_text: string
  tool: string
  changes: RewriteChange[]
}

/** Compare request */
export interface CompareRequest {
  original: string
  rewritten: string
}

/** Diff segment */
export interface DiffSegment {
  type: 'equal' | 'insert' | 'delete'
  text: string
  start?: number
  end?: number
}

/** Compare result */
export interface CompareResult {
  original: string
  rewritten: string
  segments: DiffSegment[]
}

/** Error detail */
export interface ErrorDetail {
  code: string
  message: string
  request_id?: string
}

/** Error response */
export interface ErrorResponse {
  error: ErrorDetail
}

/** Feedback request */
export interface FeedbackRequest {
  analysis_id: string
  semantic_score: number
  naturalness_score: number
  risk_score: number
  over_sanitization_score: number
  comment?: string
}

/** Risk type labels */
export const riskTypeLabels: Record<string, string> = {
  group_generalization: '群体泛化',
  identity_attribution: '身份归因',
  personality_attack: '人格攻击',
  value_denial: '价值否定',
  absolute_language: '绝对化表达',
  unsupported_intent_inference: '动机臆测',
  sarcasm: '阴阳怪气',
  dehumanization: '去人格化',
  threat: '威胁',
  coercive_command: '权力压迫',
  passive_aggression: '被动攻击',
  stereotype: '刻板印象',
  discriminatory_implication: '歧视暗示',
  fact_opinion_confusion: '事实观点混淆',
  conflict_escalation: '冲突升级',
  public_propagation_risk: '公开传播风险',
  identity: '身份标签',
  insult: '侮辱性用语',
  absolute: '绝对化表述',
  inference: '推断性表述',
  general: '潜在风险',
  emotional_escalation: '情绪升级',
  intent_inference: '动机推断',
  factual_claim: '事实判断',
}

/** Emotion labels */
export const emotionLabels: Record<string, string> = {
  '愤怒': '愤怒',
  '厌恶': '厌恶',
  '悲伤': '悲伤',
  '恐惧': '恐惧',
  '惊讶': '惊讶',
  '喜悦': '喜悦',
  '轻蔑': '轻蔑',
  '焦虑': '焦虑',
  '中性': '中性',
  '不满': '不满',
  '失望': '失望',
  '委屈': '委屈',
  '担忧': '担忧',
  anger: '愤怒',
  disgust: '厌恶',
  sadness: '悲伤',
  fear: '恐惧',
  surprise: '惊讶',
  joy: '喜悦',
  contempt: '轻蔑',
  anxiety: '焦虑',
  neutral: '中性',
}

/** Tone labels */
export const toneLabels: Record<string, string> = {
  '对抗性': '对抗性',
  '指责性': '指责性',
  '批评性': '批评性',
  '猜疑性': '猜疑性',
  '陈述性': '陈述性',
  confrontational: '对抗性',
  neutral: '中性',
  aggressive: '攻击性',
  defensive: '防御性',
  sarcastic: '讽刺性',
  passive_aggressive: '被动攻击',
  conciliatory: '和解性',
}

/** Quality dimension labels */
export const qualityLabels: Record<string, string> = {
  semantic_preservation: '语义保留',
  stance_preservation: '立场保留',
  emotion_preservation: '情绪保留',
  risk_reduction: '风险降低',
  naturalness: '自然度',
  over_sanitization: '过度净化',
}

/** Rewrite mode labels */
export const rewriteModeLabels: Record<string, string> = {
  preserve: '原意优先',
  balanced: '平衡表达',
  public: '公开发布',
}

/** Risk level labels */
export const riskLevelLabels: Record<string, string> = {
  low: '低',
  moderate: '中等',
  high: '较高',
  critical: '很高',
}
