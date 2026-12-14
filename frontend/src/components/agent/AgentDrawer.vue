<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessageBox } from 'element-plus'
import { useAgentStore } from '@/stores/agent'
import AgentMessage from './AgentMessage.vue'

const agentStore = useAgentStore()

const drawerOpen = computed({
  get: () => agentStore.open,
  set: (value) => {
    agentStore.open = value
  },
})

const showHistory = ref(false)
const draft = ref('')
const scrollRef = ref(null)
const inputRef = ref(null)
const stickToBottom = ref(true)

const suggestions = [
  '500 元以内适合通勤的女装',
  '有适合小个子的连衣裙吗',
  '我最近一笔订单到哪了',
]

const lastMessage = computed(
  () => agentStore.messages[agentStore.messages.length - 1],
)

function scrollToBottom() {
  const el = scrollRef.value
  if (el) {
    el.scrollTop = el.scrollHeight
  }
}

function handleScroll() {
  const el = scrollRef.value
  if (!el) return
  stickToBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 80
}

watch(
  () => [
    agentStore.messages.length,
    lastMessage.value?.content,
    lastMessage.value?.cards?.length,
    agentStore.statusText,
  ],
  async () => {
    await nextTick()
    if (stickToBottom.value) {
      scrollToBottom()
    }
  },
)

watch(drawerOpen, async (isOpen) => {
  if (!isOpen) return
  await nextTick()
  if (stickToBottom.value) {
    scrollToBottom()
  }
})

function handleKeydown(event) {
  if (event.key !== 'Enter' || event.shiftKey) return
  if (event.isComposing || event.keyCode === 229) return
  event.preventDefault()
  sendDraft()
}

function autoGrow(event) {
  const el = event.target
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 120)}px`
}

function resetInputHeight() {
  nextTick(() => {
    if (inputRef.value) {
      inputRef.value.style.height = 'auto'
    }
  })
}

function sendDraft() {
  const text = draft.value.trim()
  if (!text || agentStore.streaming) return
  draft.value = ''
  resetInputHeight()
  stickToBottom.value = true
  agentStore.sendMessage(text)
}

function pickSuggestion(text) {
  if (agentStore.streaming) return
  stickToBottom.value = true
  agentStore.sendMessage(text)
}

async function openConversation(id) {
  if (agentStore.streaming) return
  stickToBottom.value = true
  showHistory.value = false
  await agentStore.selectConversation(id)
}

function startNewChat() {
  if (agentStore.streaming) return
  showHistory.value = false
  stickToBottom.value = true
  agentStore.newConversation()
  nextTick(() => inputRef.value?.focus())
}

async function confirmDelete(item) {
  if (agentStore.streaming) return
  try {
    await ElMessageBox.confirm(
      `删除「${item.title}」？对话记录将无法恢复。`,
      '删除会话',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  await agentStore.removeConversation(item.id)
}
</script>

<template>
  <el-drawer
    v-model="drawerOpen"
    direction="rtl"
    size="min(440px, 100vw)"
    title="搭配顾问"
    :with-header="false"
    body-class="agent-drawer-body"
    :close-on-click-modal="true"
    @closed="showHistory = false"
  >
    <div class="agent-panel">
      <header class="panel-head">
        <div class="panel-title">
          <span class="title-mark" aria-hidden="true">序</span>
          <div>
            <h2>搭配顾问</h2>
            <p>只读导购 · 不改订单</p>
          </div>
        </div>
        <div class="head-actions">
          <button
            type="button"
            class="head-btn"
            :class="{ active: showHistory }"
            title="历史会话"
            aria-label="历史会话"
            :disabled="agentStore.streaming"
            @click="showHistory = !showHistory"
          >
            <el-icon><Clock /></el-icon>
          </button>
          <button
            type="button"
            class="head-btn"
            title="新对话"
            aria-label="新对话"
            :disabled="agentStore.streaming"
            @click="startNewChat"
          >
            <el-icon><Plus /></el-icon>
          </button>
          <button
            type="button"
            class="head-btn"
            title="关闭"
            aria-label="关闭"
            @click="agentStore.closeDrawer()"
          >
            <el-icon><Close /></el-icon>
          </button>
        </div>
      </header>

      <div class="panel-body">
        <section v-if="showHistory" class="history-view" aria-label="历史会话">
          <div class="history-top">
            <div>
              <p class="kicker">历史会话</p>
              <h3>接着上次聊</h3>
            </div>
            <button
              type="button"
              class="text-btn"
              :disabled="agentStore.streaming"
              @click="startNewChat"
            >
              <el-icon><Plus /></el-icon>
              新对话
            </button>
          </div>

          <div v-if="!agentStore.conversations.length" class="history-empty">
            还没有历史会话。<br />
            回到对话，问一句就会保存在这里。
          </div>
          <ul v-else class="history-list">
            <li
              v-for="item in agentStore.conversations"
              :key="item.id"
              class="history-row"
              :class="{ active: item.id === agentStore.activeId }"
            >
              <button
                type="button"
                class="history-main"
                :disabled="agentStore.streaming"
                @click="openConversation(item.id)"
              >
                <span class="history-title">{{ item.title }}</span>
                <span class="history-go">
                  继续对话
                  <el-icon><ArrowRight /></el-icon>
                </span>
              </button>
              <button
                type="button"
                class="history-del"
                title="删除会话"
                aria-label="删除会话"
                :disabled="agentStore.streaming"
                @click="confirmDelete(item)"
              >
                <el-icon><Delete /></el-icon>
              </button>
            </li>
          </ul>
        </section>

        <template v-else>
          <div v-if="agentStore.loadingConversation" class="panel-loading">
            正在打开会话…
          </div>

          <div v-else-if="!agentStore.messages.length" class="welcome">
            <p class="kicker">衣序 · SHOPPING GUIDE</p>
            <h3>今天想找点什么？</h3>
            <p class="welcome-copy">
              告诉我预算、场合、颜色或尺码，我会从在售商品里帮你挑。也可以查自己的订单和物流。
            </p>
            <div class="suggestions">
              <button
                v-for="text in suggestions"
                :key="text"
                type="button"
                class="suggestion"
                @click="pickSuggestion(text)"
              >
                <span>{{ text }}</span>
                <el-icon><ArrowRight /></el-icon>
              </button>
            </div>
            <p class="welcome-note">
              只提供查询和建议，不会替你加购、下单或修改订单。
            </p>
          </div>

          <div
            v-else
            ref="scrollRef"
            class="messages"
            aria-live="polite"
            @scroll="handleScroll"
          >
            <AgentMessage
              v-for="message in agentStore.messages"
              :key="message.id"
              :message="message"
              @navigate="agentStore.closeDrawer()"
            />
            <div
              v-if="agentStore.streaming && agentStore.statusText"
              class="tool-status"
              role="status"
            >
              <span class="status-dot" aria-hidden="true"></span>
              {{ agentStore.statusText }}
            </div>
          </div>
        </template>
      </div>

      <div v-if="agentStore.errorText" class="error-banner" role="alert">
        <span>{{ agentStore.errorText }}</span>
        <button
          type="button"
          aria-label="关闭提示"
          @click="agentStore.clearError()"
        >
          <el-icon><Close /></el-icon>
        </button>
      </div>

      <footer v-if="!showHistory" class="composer">
        <div class="composer-box">
          <textarea
            ref="inputRef"
            v-model="draft"
            class="composer-input"
            rows="1"
            maxlength="2000"
            :disabled="agentStore.streaming"
            :placeholder="
              agentStore.streaming
                ? '正在生成回答…'
                : '说说想找的衣服，或输入订单问题…'
            "
            aria-label="输入消息"
            @input="autoGrow"
            @keydown="handleKeydown"
          ></textarea>
          <button
            v-if="agentStore.streaming"
            type="button"
            class="composer-btn stop"
            aria-label="停止生成"
            title="停止生成"
            @click="agentStore.stopStreaming()"
          >
            <el-icon><VideoPause /></el-icon>
            <span>停止</span>
          </button>
          <button
            v-else
            type="button"
            class="composer-btn"
            aria-label="发送消息"
            :disabled="!draft.trim()"
            @click="sendDraft"
          >
            <el-icon><Promotion /></el-icon>
            <span>发送</span>
          </button>
        </div>
        <p class="composer-note">仅提供查询与建议，不会修改你的购物车或订单。</p>
      </footer>
    </div>
  </el-drawer>
</template>

<style>
.agent-drawer-body {
  display: flex;
  flex-direction: column;
  padding: 0 !important;
  overflow: hidden !important;
  background: var(--paper);
}
</style>

<style scoped>
.agent-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  background: var(--paper);
  color: var(--ink);
}

.panel-head {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 15px 18px;
  border-bottom: 1px solid var(--line);
  background: var(--white);
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}

.title-mark {
  flex: 0 0 auto;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  background: var(--forest-deep);
  color: var(--paper);
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  line-height: 1;
  border-radius: 2px;
}

.panel-title h2 {
  margin: 0;
  font-size: 17px;
  letter-spacing: 0.08em;
}

.panel-title p {
  margin: 3px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.1em;
}

.head-actions {
  flex: 0 0 auto;
  display: flex;
  gap: 6px;
}

.head-btn {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: transparent;
  color: var(--ink-soft);
  cursor: pointer;
  transition:
    border-color 180ms ease,
    color 180ms ease,
    background-color 180ms ease;
}

.head-btn:hover:not(:disabled) {
  border-color: var(--ink);
  background: var(--white);
  color: var(--ink);
}

.head-btn.active {
  border-color: var(--forest);
  background: var(--forest);
  color: var(--paper);
}

.head-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.panel-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.messages {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 20px 18px 10px;
  overflow-y: auto;
  overscroll-behavior: contain;
}

.welcome {
  flex: 1;
  padding: 30px 24px 24px;
  overflow-y: auto;
}

.kicker {
  margin: 0 0 8px;
  color: var(--ink-soft);
  font-size: 10.5px;
  letter-spacing: 0.18em;
}

.welcome h3 {
  margin: 0 0 14px;
  font-size: 26px;
  line-height: 1.35;
  letter-spacing: 0.04em;
}

.welcome-copy {
  max-width: 320px;
  margin: 0 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
}

.suggestions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.suggestion {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  padding: 12px 13px;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--white);
  color: var(--ink);
  font-size: 13px;
  line-height: 1.5;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 180ms ease,
    background-color 180ms ease,
    color 180ms ease;
}

.suggestion:hover {
  border-color: var(--forest);
  background: var(--paper-deep);
  color: var(--forest-deep);
}

.suggestion .el-icon {
  flex: 0 0 auto;
  color: var(--ink-soft);
  font-size: 12px;
}

.welcome-note {
  margin: 22px 0 0;
  padding-top: 14px;
  border-top: 1px dashed var(--line);
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.7;
}

.panel-loading {
  flex: 1;
  padding: 48px 24px;
  color: var(--ink-soft);
  font-size: 13px;
  text-align: center;
}

.tool-status {
  display: inline-flex;
  align-items: center;
  align-self: flex-start;
  gap: 7px;
  margin-left: 34px;
  padding: 2px 2px 4px;
  color: var(--ink-soft);
  font-size: 12px;
  letter-spacing: 0.02em;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--forest);
  animation: status-pulse 1.2s ease-in-out infinite;
}

.history-view {
  flex: 1;
  padding: 18px;
  overflow-y: auto;
}

.history-top {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.history-top .kicker {
  margin-bottom: 5px;
}

.history-top h3 {
  margin: 0;
  font-size: 21px;
  letter-spacing: 0.04em;
}

.text-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 0;
  border: 0;
  border-bottom: 1px solid currentColor;
  background: transparent;
  color: var(--forest-deep);
  font-size: 12px;
  letter-spacing: 0.04em;
  cursor: pointer;
}

.text-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.history-empty {
  padding: 38px 14px;
  border: 1px dashed var(--line);
  background: rgba(255, 252, 246, 0.55);
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
  text-align: center;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.history-row {
  display: flex;
  align-items: stretch;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--white);
  transition: border-color 180ms ease;
}

.history-row:hover {
  border-color: var(--forest);
}

.history-row.active {
  border-color: var(--forest);
  box-shadow: inset 3px 0 0 var(--forest);
}

.history-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
  padding: 12px 13px;
  border: 0;
  background: transparent;
  color: var(--ink);
  text-align: left;
  cursor: pointer;
}

.history-main:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.history-title {
  font-size: 13px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.history-go {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.history-go .el-icon {
  font-size: 10px;
}

.history-del {
  flex: 0 0 42px;
  display: grid;
  place-items: center;
  padding: 0;
  border: 0;
  border-left: 1px solid var(--line);
  background: transparent;
  color: var(--ink-soft);
  cursor: pointer;
  transition:
    color 180ms ease,
    background-color 180ms ease;
}

.history-del:hover:not(:disabled) {
  background: rgba(201, 143, 138, 0.14);
  color: #8a5a52;
}

.history-del:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.error-banner {
  flex: 0 0 auto;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin: 0 18px 10px;
  padding: 9px 11px;
  border: 1px solid rgba(201, 143, 138, 0.55);
  border-radius: 2px;
  background: #f5e6e2;
  color: #7a3f38;
  font-size: 12px;
  line-height: 1.6;
}

.error-banner button {
  flex: 0 0 auto;
  display: grid;
  place-items: center;
  padding: 2px;
  border: 0;
  background: transparent;
  color: inherit;
  cursor: pointer;
}

.composer {
  flex: 0 0 auto;
  padding: 12px 18px 13px;
  border-top: 1px solid var(--line);
  background: var(--white);
}

.composer-box {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 8px 8px 8px 12px;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--paper);
  transition:
    border-color 180ms ease,
    box-shadow 180ms ease;
}

.composer-box:focus-within {
  border-color: var(--forest);
  box-shadow: 0 0 0 3px rgba(62, 90, 70, 0.08);
}

.composer-input {
  flex: 1;
  min-width: 0;
  min-height: 30px;
  max-height: 120px;
  padding: 4px 0;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-family: inherit;
  font-size: 13.5px;
  line-height: 1.65;
  resize: none;
  outline: none;
  overflow-y: auto;
}

.composer-input::placeholder {
  color: #989586;
}

.composer-input:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.composer-btn {
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  height: 34px;
  padding: 0 12px;
  border: 1px solid var(--forest);
  border-radius: 2px;
  background: var(--forest);
  color: var(--paper);
  font-size: 12px;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    color 180ms ease;
}

.composer-btn:hover:not(:disabled) {
  background: var(--forest-deep);
  border-color: var(--forest-deep);
}

.composer-btn:disabled {
  border-color: var(--line);
  background: transparent;
  color: #a3a094;
  cursor: not-allowed;
}

.composer-btn.stop {
  border-color: var(--forest);
  background: transparent;
  color: var(--forest-deep);
}

.composer-btn.stop:hover:not(:disabled) {
  background: var(--paper-deep);
  border-color: var(--forest-deep);
}

.composer-note {
  margin: 8px 0 0;
  color: var(--ink-soft);
  font-size: 10.5px;
  letter-spacing: 0.03em;
  text-align: center;
}

@keyframes status-pulse {
  0%,
  100% {
    opacity: 0.3;
    transform: scale(0.8);
  }
  50% {
    opacity: 1;
    transform: scale(1);
  }
}

@media (max-width: 480px) {
  .panel-head {
    padding: 12px 14px;
  }

  .messages {
    padding: 16px 14px 8px;
  }

  .welcome {
    padding: 24px 18px 20px;
  }

  .welcome h3 {
    font-size: 23px;
  }

  .history-view {
    padding: 14px;
  }

  .error-banner {
    margin: 0 14px 8px;
  }

  .composer {
    padding: 10px 12px 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .status-dot {
    animation: none;
  }
}
</style>
