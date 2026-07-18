/** LLM Settings API client */

import client from './client'
import type {
  LLMSettingsPublic,
  LLMSettingsUpdate,
  SaveResult,
  ConnectionTestRequest,
  ConnectionTestResult,
  ModelListRequest,
  ModelListResult,
  LLMCallDiagnostic,
  DiagnosticStats,
  ProviderPreset,
} from '../types/llmSettings'

const BASE = '/admin/llm'

export async function getSettings(): Promise<LLMSettingsPublic> {
  const res = await client.get<LLMSettingsPublic>(`${BASE}/settings`)
  return res.data
}

export async function updateSettings(data: LLMSettingsUpdate): Promise<SaveResult> {
  const res = await client.put<SaveResult>(`${BASE}/settings`, data)
  return res.data
}

export async function testConnection(data: ConnectionTestRequest): Promise<ConnectionTestResult> {
  const res = await client.post<ConnectionTestResult>(`${BASE}/test-connection`, data)
  return res.data
}

export async function listModels(data: ModelListRequest): Promise<ModelListResult> {
  const res = await client.post<ModelListResult>(`${BASE}/models`, data)
  return res.data
}

export async function clearApiKey(): Promise<{ success: boolean; message: string }> {
  const res = await client.delete(`${BASE}/api-key`)
  return res.data
}

export async function getDiagnostics(): Promise<LLMCallDiagnostic[]> {
  const res = await client.get<LLMCallDiagnostic[]>(`${BASE}/diagnostics`)
  return res.data
}

export async function clearDiagnostics(): Promise<{ success: boolean; message: string }> {
  const res = await client.delete(`${BASE}/diagnostics`)
  return res.data
}

export async function resetSettings(): Promise<SaveResult> {
  const res = await client.post<SaveResult>(`${BASE}/reset`)
  return res.data
}

export async function getPresets(): Promise<Record<string, ProviderPreset>> {
  const res = await client.get<Record<string, ProviderPreset>>(`${BASE}/presets`)
  return res.data
}

export async function getStats(): Promise<DiagnosticStats> {
  const res = await client.get<DiagnosticStats>(`${BASE}/stats`)
  return res.data
}
