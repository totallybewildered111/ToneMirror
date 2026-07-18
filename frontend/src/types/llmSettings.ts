/** LLM Management Center types — aligned with backend schemas/llm_settings.py */

export type LLMMode = 'mock' | 'llm' | 'hybrid'
export type ActiveMode = LLMMode | 'fallback'
export type APIStyle = 'chat_completions' | 'responses'
export type ConfigSource = 'environment' | 'runtime_file' | 'default' | 'fallback'

export interface LLMSettingsPublic {
  configured_mode: LLMMode
  active_mode: ActiveMode
  provider: string
  base_url: string
  api_key_configured: boolean
  model: string
  api_style: APIStyle
  timeout_seconds: number
  max_retries: number
  temperature: number
  max_output_tokens: number
  rewrite_parallel: boolean
  consistency_review_enabled: boolean
  json_repair_enabled: boolean
  fallback_enabled: boolean
  fallback_mode: string
  config_source: ConfigSource
  restart_required: boolean
  warnings: string[]
}

export interface LLMSettingsUpdate {
  mode: LLMMode
  provider: string
  base_url: string
  api_key?: string | null
  clear_api_key?: boolean
  model: string
  api_style: APIStyle
  timeout_seconds: number
  max_retries: number
  temperature: number
  max_output_tokens: number
  rewrite_parallel: boolean
  consistency_review_enabled: boolean
  json_repair_enabled: boolean
  fallback_enabled: boolean
  fallback_mode: string
}

export interface SaveResult {
  saved: boolean
  applied: boolean
  restart_required: boolean
  message: string
  warnings: string[]
  client_reloaded: boolean
  business_pipeline_ready: boolean
  configured_mode: LLMMode
  active_mode: ActiveMode
}

export interface ConnectionTestRequest {
  provider: string
  base_url: string
  api_key?: string | null
  model: string
  api_style: APIStyle
  timeout_seconds: number
}

export interface ConnectionTestResult {
  success: boolean
  stage: string
  latency_ms: number
  http_status: number | null
  model: string
  api_style: string
  message: string
  error_code: string | null
  suggestions: string[]
  warnings: string[]
}

export interface ModelListRequest {
  base_url: string
  api_key?: string | null
  provider: string
}

export interface ModelInfo {
  id: string
  label: string
  owned_by: string
  recommended: boolean
}

export interface ModelListResult {
  success: boolean
  models: ModelInfo[]
  warnings: string[]
  message: string
}

export interface ProviderPreset {
  label: string
  base_url: string
  api_style: string
  supports_model_listing: boolean
}

export interface LLMCallDiagnostic {
  request_id: string
  operation: string
  model: string
  api_style: string
  success: boolean
  latency_ms: number
  retry_count: number
  error_type: string | null
  fallback_used: boolean
  created_at: string
}

export interface DiagnosticStats {
  total_calls: number
  success_count: number
  failure_count: number
  success_rate: number
  avg_latency_ms: number
  last_success_at: string | null
  last_failure_at: string | null
}

// Label maps
export const modeLabels: Record<LLMMode, string> = {
  mock: '演示模式',
  llm: '真实模型',
  hybrid: '混合分析',
}

export const activeModeLabels: Record<ActiveMode, string> = {
  mock: '演示模式',
  llm: '真实模型',
  hybrid: '混合分析',
  fallback: 'Mock 降级',
}

export const apiStyleLabels: Record<APIStyle, string> = {
  chat_completions: 'Chat Completions',
  responses: 'Responses',
}

export const configSourceLabels: Record<ConfigSource, string> = {
  environment: '环境变量',
  runtime_file: '本地运行时配置',
  default: '默认配置',
  fallback: '降级配置',
}

export const operationLabels: Record<string, string> = {
  analysis: '分析',
  rewrite_preserve: '改写-保留',
  rewrite_balanced: '改写-平衡',
  rewrite_public: '改写-公开',
  consistency_review: '一致性审核',
  json_repair: 'JSON 修复',
  connection_test: '连接测试',
  model_listing: '模型列表',
}

export const providerLabels: Record<string, string> = {
  custom: '自定义',
  openai: 'OpenAI',
  deepseek: 'DeepSeek',
  siliconflow: 'SiliconFlow',
  openrouter: 'OpenRouter',
  ollama: 'Ollama',
}
