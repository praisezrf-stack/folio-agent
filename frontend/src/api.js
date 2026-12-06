const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/backend').replace(/\/$/, '')

async function request(path, options) {
  const headers = new Headers(options?.headers)
  const token = sessionStorage.getItem('folio_token')
  if (token && path !== '/login') headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`${baseUrl}${path}`, { ...options, headers })
  if (!response.ok) {
    if (response.status === 401 && path !== '/login' && token === sessionStorage.getItem('folio_token')) {
      window.dispatchEvent(new Event('folio-session-expired'))
    }
    const result = await response.json().catch(() => ({}))
    throw new Error(result.detail || `请求失败（${response.status}），请检查接口服务`)
  }
  return response.json()
}

async function conversationRequest(path, options) {
  const result = await request(path, options)
  if (result.code !== 200) throw new Error(result.msg || '会话请求失败')
  return result.msg
}

export function createConversation(title) {
  return conversationRequest('/api/conversations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title }),
  })
}

export function getConversations() {
  return conversationRequest('/api/conversations')
}

export async function getConversationMessages(id) {
  const rows = await conversationRequest(`/api/conversations/${encodeURIComponent(id)}/messages`)
  return (rows ?? []).map(([, role, content]) => ({ role, content }))
}

export async function uploadDocument(file) {
  const body = new FormData()
  body.append('file', file)
  const result = await request('/api/documents', { method: 'POST', body })
  if (result.code !== 200) throw new Error(result.msg)
  return { id: result.content[0][0] }
}

export function getDocuments(id = '') {
  return request(`/api/documents?${new URLSearchParams({ id })}`)
}

export async function askQuestion(content, conversationId) {
  const result = await conversationRequest('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, conversation_id: conversationId }),
  })
  return { content: result.answer, sources: result.sources }
}

export async function login(name, password) {
  const result = await request('/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, password }),
  })
  if (result.code !== 200 || !result.token) throw new Error(result.msg || '登录失败')
  return result
}
