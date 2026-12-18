export const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1/').replace(/\/?$/, '/')
let csrf = ''
let language = localStorage.getItem('language') || 'tr'
export function setLanguage(value: string) { language = value }
export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public fields: Record<string, string[]> = {}) {super(message)}
}
export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = options.method || 'GET'
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  headers.set('Accept-Language', language)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrf) headers.set('X-CSRFToken', csrf)
  const response = await fetch(API_BASE + path, {...options, headers, credentials: 'include'})
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new ApiError(response.status, body.error?.code || 'network_error', body.error?.message || `HTTP ${response.status}`, body.error?.fields || {})
  if (body.csrf_token) csrf = body.csrf_token
  return body as T
}
const retryKeys = new Map<string,string>()
export async function write<T>(path: string, data: unknown, method = 'POST', key?: string): Promise<T> {
  const body=JSON.stringify(data), fingerprint=method+' '+path+' '+body
  const actualKey=key||retryKeys.get(fingerprint)||crypto.randomUUID()
  retryKeys.set(fingerprint,actualKey)
  if(retryKeys.size>100)retryKeys.delete(retryKeys.keys().next().value!)
  try {
    const value=await api<T>(path,{method,body,headers:{'Idempotency-Key':actualKey}})
    retryKeys.delete(fingerprint)
    return value
  } catch(error) {
    // A known HTTP rejection is safe to resubmit. A lost response must reuse its key.
    if(error instanceof ApiError)retryKeys.delete(fingerprint)
    throw error
  }
}
export function integer(value: string | undefined): number | null {return value ? Number(value) : null}
export function requiredErrors(values: Record<string,string>, fields: {key: string; required?: boolean}[]) {
  return Object.fromEntries(fields.filter(f => f.required && !String(values[f.key] || '').trim()).map(f => [f.key, ['Bu alan zorunludur.']]))
}
