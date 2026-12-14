import { ElMessage } from 'element-plus'
import { clearAuth, getToken } from '@/utils/auth'

const BASE = '/agent-api'
let redirecting = false

export class AgentApiError extends Error {
  constructor(message, { status = 0, code = '' } = {}) {
    super(message)
    this.name = 'AgentApiError'
    this.status = status
    this.code = code
  }
}

function authHeaders(extra = {}) {
  const token = getToken()
  return {
    ...extra,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

export function handleUnauthorized() {
  if (redirecting) return
  redirecting = true
  clearAuth()
  ElMessage.error('登录已过期，请重新登录')
  window.location.href = '/login'
}

async function buildError(response) {
  let message = ''
  try {
    const body = await response.json()
    if (typeof body?.detail === 'string') {
      message = body.detail
    } else if (typeof body?.message === 'string') {
      message = body.message
    }
  } catch {
    // non-JSON error body
  }
  if (!message) {
    message =
      response.status >= 500 ? '导购服务暂时不可用，请稍后再试' : '请求失败，请稍后再试'
  }
  return new AgentApiError(message, { status: response.status })
}

async function requestJson(path, options = {}) {
  let response
  try {
    response = await fetch(`${BASE}${path}`, {
      ...options,
      headers: authHeaders({
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      }),
    })
  } catch {
    throw new AgentApiError('无法连接导购服务，请确认服务已启动')
  }
  if (response.status === 401) {
    handleUnauthorized()
    throw new AgentApiError('登录已过期，请重新登录', {
      status: 401,
      code: 'unauthorized',
    })
  }
  if (!response.ok) {
    throw await buildError(response)
  }
  if (response.status === 204) {
    return null
  }
  try {
    return await response.json()
  } catch {
    throw new AgentApiError('导购服务返回了无法解析的数据')
  }
}

export function listAgentConversations() {
  return requestJson('/v1/conversations')
}

export function getAgentConversation(id) {
  return requestJson(`/v1/conversations/${id}/messages`)
}

export function deleteAgentConversation(id) {
  return requestJson(`/v1/conversations/${id}`, { method: 'DELETE' })
}

/**
 * Stream one assistant turn. Calls onEvent(name, payload) for each SSE event.
 * Resolves when the HTTP stream ends, including streams that end with an error
 * event; transport failures and HTTP errors reject.
 */
export async function streamAgentChat({ conversationId, message, signal, onEvent }) {
  const body = { message }
  if (conversationId !== null && conversationId !== undefined) {
    body.conversation_id = conversationId
  }

  let response
  try {
    response = await fetch(`${BASE}/v1/chat`, {
      method: 'POST',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new AgentApiError('无法连接导购服务，请确认服务已启动')
  }

  if (response.status === 401) {
    handleUnauthorized()
    throw new AgentApiError('登录已过期，请重新登录', {
      status: 401,
      code: 'unauthorized',
    })
  }
  if (!response.ok) {
    throw await buildError(response)
  }
  if (!response.body) {
    throw new AgentApiError('当前浏览器不支持流式响应')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  const emitBlock = (block) => {
    let event = 'message'
    const dataLines = []
    for (const line of block.split('\n')) {
      if (!line || line.startsWith(':')) continue
      const colon = line.indexOf(':')
      const field = colon === -1 ? line : line.slice(0, colon)
      let value = colon === -1 ? '' : line.slice(colon + 1)
      if (value.startsWith(' ')) value = value.slice(1)
      if (field === 'event') event = value
      else if (field === 'data') dataLines.push(value)
    }
    if (!dataLines.length) return
    let payload
    try {
      payload = JSON.parse(dataLines.join('\n'))
    } catch {
      return
    }
    onEvent(event, payload)
  }

  const drain = (final = false) => {
    buffer = buffer.replace(/\r\n/g, '\n')
    let boundary = buffer.indexOf('\n\n')
    while (boundary !== -1) {
      const block = buffer.slice(0, boundary)
      buffer = buffer.slice(boundary + 2)
      if (block.trim()) emitBlock(block)
      boundary = buffer.indexOf('\n\n')
    }
    if (final && buffer.trim()) {
      emitBlock(buffer)
      buffer = ''
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      drain()
    }
    buffer += decoder.decode()
    drain(true)
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new AgentApiError('连接中断，请稍后再试')
  } finally {
    reader.releaseLock()
  }
}
