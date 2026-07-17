import axios from 'axios'
import type { AxiosInstance, InternalAxiosRequestConfig, AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'
import type {
  AnalysisRequest,
  AnalysisResult,
  RewriteRequest,
  RewriteAllResult,
  TransformRequest,
  TransformResult,
  CompareRequest,
  CompareResult,
  FeedbackRequest,
  ErrorResponse,
} from '../types/analysis'

const client: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

client.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error) => {
    if (error.response) {
      const data = error.response.data
      const message =
        data?.error?.message ||
        data?.detail ||
        (typeof data?.error === 'string' ? data.error : null) ||
        '请求失败，请稍后重试'
      ElMessage.error(message)
    } else if (error.request) {
      ElMessage.error('网络连接失败，请检查网络设置')
    } else {
      ElMessage.error('请求配置错误')
    }
    return Promise.reject(error)
  }
)

export async function healthCheck(): Promise<{ status: string }> {
  const response = await client.get<{ status: string }>('/health')
  return response.data
}

export async function analyzeText(req: AnalysisRequest): Promise<AnalysisResult> {
  const response = await client.post<AnalysisResult>('/analyze', req)
  return response.data
}

export async function rewriteText(req: RewriteRequest): Promise<RewriteAllResult> {
  const response = await client.post<RewriteAllResult>('/rewrite', req)
  return response.data
}

export async function transformText(req: TransformRequest): Promise<TransformResult> {
  const response = await client.post<TransformResult>('/transform', req)
  return response.data
}

export async function compareText(req: CompareRequest): Promise<CompareResult> {
  const response = await client.post<CompareResult>('/compare', req)
  return response.data
}

export async function submitFeedback(req: FeedbackRequest): Promise<{ message: string }> {
  const response = await client.post<{ message: string }>('/feedback', req)
  return response.data
}

export default client
