import { reactive, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  deleteAgentConversation,
  getAgentConversation,
  handleUnauthorized,
  listAgentConversations,
  streamAgentChat,
} from '@/api/agent'

const MAX_MESSAGE_CHARS = 2000

function toMessage(row) {
  return {
    id: row.id,
    role: row.role,
    content: row.content || '',
    cards: Array.isArray(row.cards) ? row.cards : [],
    sources: Array.isArray(row.sources) ? row.sources : [],
    status: row.status || 'complete',
    pending: false,
  }
}

export const useAgentStore = defineStore('agent', () => {
  const open = ref(false)
  const conversations = ref([])
  const activeId = ref(null)
  const messages = ref([])
  const streaming = ref(false)
  const statusText = ref('')
  const errorText = ref('')
  const loadingConversation = ref(false)

  let controller = null
  let epoch = 0
  let localSeq = 0

  function reset() {
    epoch += 1
    controller?.abort()
    controller = null
    open.value = false
    conversations.value = []
    activeId.value = null
    messages.value = []
    streaming.value = false
    statusText.value = ''
    errorText.value = ''
    loadingConversation.value = false
  }

  function openDrawer() {
    open.value = true
    if (!conversations.value.length) {
      loadConversations({ silent: false })
    }
  }

  function closeDrawer() {
    open.value = false
  }

  async function loadConversations({ silent = false } = {}) {
    const myEpoch = epoch
    try {
      const rows = await listAgentConversations()
      if (myEpoch !== epoch) return
      conversations.value = Array.isArray(rows) ? rows : []
    } catch (error) {
      if (myEpoch === epoch && !silent) {
        errorText.value = error?.message || '加载历史会话失败'
      }
    }
  }

  async function selectConversation(id) {
    if (streaming.value) return
    const myEpoch = epoch
    errorText.value = ''
    loadingConversation.value = true
    try {
      const data = await getAgentConversation(id)
      if (myEpoch !== epoch) return
      activeId.value = data.conversation.id
      messages.value = (data.messages || []).map(toMessage)
    } catch (error) {
      if (myEpoch === epoch) {
        errorText.value = error?.message || '加载会话失败'
      }
    } finally {
      if (myEpoch === epoch) {
        loadingConversation.value = false
      }
    }
  }

  function newConversation() {
    if (streaming.value) return
    activeId.value = null
    messages.value = []
    errorText.value = ''
    statusText.value = ''
  }

  async function removeConversation(id) {
    if (streaming.value) return
    const myEpoch = epoch
    try {
      await deleteAgentConversation(id)
      if (myEpoch !== epoch) return
      conversations.value = conversations.value.filter((item) => item.id !== id)
      if (activeId.value === id) {
        activeId.value = null
        messages.value = []
      }
    } catch (error) {
      if (myEpoch === epoch) {
        errorText.value = error?.message || '删除会话失败'
      }
    }
  }

  function dropMessage(id) {
    messages.value = messages.value.filter((item) => item.id !== id)
  }

  async function sendMessage(rawText) {
    const text = (rawText ?? '').trim()
    if (!text || streaming.value) return
    if (text.length > MAX_MESSAGE_CHARS) {
      errorText.value = `消息不能超过 ${MAX_MESSAGE_CHARS} 字`
      return
    }

    const myEpoch = epoch
    const seq = ++localSeq
    const userId = `local-user-${seq}`
    const assistantId = `local-assistant-${seq}`
    errorText.value = ''
    statusText.value = '正在连接'
    streaming.value = true
    messages.value.push({
      id: userId,
      role: 'user',
      content: text,
      cards: [],
      sources: [],
      status: 'complete',
      pending: false,
    })
    const assistant = reactive({
      id: assistantId,
      role: 'assistant',
      content: '',
      cards: [],
      sources: [],
      status: 'streaming',
      pending: true,
    })
    messages.value.push(assistant)

    controller = new AbortController()
    let gotMeta = false
    let reachedEnd = false
    let unauthorized = false

    try {
      await streamAgentChat({
        conversationId: activeId.value,
        message: text,
        signal: controller.signal,
        onEvent(event, data) {
          if (myEpoch !== epoch) return
          if (event === 'meta') {
            gotMeta = true
            if (data.conversation_id != null) activeId.value = data.conversation_id
            if (data.message_id != null) assistant.id = data.message_id
          } else if (event === 'status') {
            statusText.value = data.text || ''
          } else if (event === 'delta') {
            assistant.content += data.text || ''
            statusText.value = ''
          } else if (event === 'cards') {
            assistant.cards = Array.isArray(data.cards) ? data.cards : []
          } else if (event === 'sources') {
            assistant.sources = Array.isArray(data.sources) ? data.sources : []
          } else if (event === 'done') {
            reachedEnd = true
            assistant.status = data.status || 'complete'
            assistant.pending = false
            statusText.value = ''
          } else if (event === 'error') {
            reachedEnd = true
            assistant.pending = false
            assistant.status = 'interrupted'
            statusText.value = ''
            if (data.code === 'unauthorized') {
              unauthorized = true
              handleUnauthorized()
              return
            }
            errorText.value = data.message || '助手暂时不可用，请稍后再试'
          }
        },
      })
      if (myEpoch !== epoch) return

      assistant.pending = false
      if (!reachedEnd) {
        assistant.status = 'interrupted'
        if (!assistant.content && !assistant.cards.length) {
          dropMessage(assistant.id)
        }
        errorText.value = errorText.value || '回答中断了，请再试一次。'
      } else if (!assistant.content && !assistant.cards.length) {
        dropMessage(assistant.id)
      }
    } catch (error) {
      if (myEpoch !== epoch) return
      assistant.pending = false
      assistant.status = 'interrupted'
      statusText.value = ''
      if (!gotMeta) {
        // The request never started a server-side answer: roll back both bubbles.
        dropMessage(assistant.id)
        dropMessage(userId)
        if (error?.status === 404) {
          activeId.value = null
        }
      } else if (!assistant.content && !assistant.cards.length) {
        dropMessage(assistant.id)
      }
      if (error?.name === 'AbortError') {
        if (!gotMeta) errorText.value = ''
      } else if (error?.code === 'unauthorized') {
        unauthorized = true
      } else {
        errorText.value = error?.message || '连接导购服务失败，请稍后再试'
      }
    } finally {
      if (myEpoch === epoch) {
        streaming.value = false
        statusText.value = ''
        controller = null
        if (gotMeta && !unauthorized) {
          await loadConversations({ silent: true })
        }
      }
    }
  }

  function stopStreaming() {
    controller?.abort()
  }

  function clearError() {
    errorText.value = ''
  }

  return {
    open,
    conversations,
    activeId,
    messages,
    streaming,
    statusText,
    errorText,
    loadingConversation,
    reset,
    openDrawer,
    closeDrawer,
    loadConversations,
    selectConversation,
    newConversation,
    removeConversation,
    sendMessage,
    stopStreaming,
    clearError,
  }
})
