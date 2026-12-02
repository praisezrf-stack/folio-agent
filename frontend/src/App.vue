<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import {
  askQuestion, createConversation, getConversationMessages, getConversations,
  getDocuments, login, uploadDocument,
} from './api'

const username = ref('')
const password = ref('')
const loginError = ref('')
const loggingIn = ref(false)
const authenticated = ref(false)
let expiryTimer
let sessionVersion = 0

function tokenExpiry(token) {
  try {
    const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    return JSON.parse(atob(payload)).exp * 1000 || 0
  } catch {
    return 0
  }
}

function logout(message = '') {
  sessionVersion++
  clearTimeout(expiryTimer)
  sessionStorage.removeItem('folio_token')
  sessionStorage.removeItem('folio_name')
  authenticated.value = false
  documents.value = []
  documentsError.value = ''
  conversations.value = []
  activeConversation.value = null
  conversationError.value = ''
  conversationBusy.value = false
  messages.value = []
  question.value = ''
  error.value = ''
  password.value = ''
  loginError.value = message
}

function startSession(token, name) {
  const remaining = tokenExpiry(token) - Date.now()
  if (remaining <= 0) {
    logout('登录已过期，请重新登录')
    return false
  }
  sessionStorage.setItem('folio_token', token)
  sessionStorage.setItem('folio_name', name)
  username.value = name
  authenticated.value = true
  expiryTimer = setTimeout(() => logout('登录已过期，请重新登录'), remaining)
  loadDocuments()
  loadConversations()
  return true
}

async function submitLogin() {
  if (loggingIn.value) return
  loggingIn.value = true
  loginError.value = ''
  try {
    const result = await login(username.value.trim(), password.value)
    password.value = ''
    startSession(result.token, result.name)
  } catch (err) {
    loginError.value = err.message
  } finally {
    loggingIn.value = false
  }
}

function handleExpired() {
  logout('登录已失效，请重新登录')
}

const documents = ref([])
const messages = ref([])
const question = ref('')
const uploading = ref(false)
const loadingDocuments = ref(true)
const documentsError = ref('')
const sending = ref(false)
const error = ref('')
const conversation = ref(null)
const conversations = ref([])
const activeConversation = ref(null)
const conversationBusy = ref(false)
const conversationError = ref('')
const readyDocuments = computed(() => documents.value.filter(doc => doc.status === 'ready'))
const suggestions = ['总结这些文档的核心内容', '文档中有哪些重要结论？', '提取文档里的关键数据']

async function loadDocuments() {
  const version = sessionVersion
  loadingDocuments.value = true
  documentsError.value = ''
  try {
    const rows = await getDocuments()
    if (version === sessionVersion) documents.value = rows.map(([name]) => ({ name, status: 'saved' }))
  } catch (err) {
    if (version === sessionVersion) documentsError.value = err.message
  } finally {
    if (version === sessionVersion) loadingDocuments.value = false
  }
}

async function updateConversations(action) {
  if (conversationBusy.value || sending.value) return
  const version = sessionVersion
  conversationBusy.value = true
  conversationError.value = ''
  try {
    await action(() => version === sessionVersion)
  } catch (err) {
    if (version === sessionVersion) conversationError.value = err.message
  } finally {
    if (version === sessionVersion) conversationBusy.value = false
  }
}

function loadConversations() {
  return updateConversations(async isCurrent => {
    const rows = await getConversations()
    if (isCurrent()) conversations.value = rows
  })
}

function showConversation(item, history) {
  activeConversation.value = item
  messages.value = history
  question.value = ''
  error.value = ''
  scrollToBottom()
}

function newConversation() {
  return updateConversations(async isCurrent => {
    const item = await createConversation('新会话')
    if (!isCurrent()) return
    conversations.value.unshift(item)
    showConversation(item, [])
  })
}

function openConversation(item) {
  return updateConversations(async isCurrent => {
    const history = await getConversationMessages(item.id)
    if (isCurrent()) showConversation(item, history)
  })
}

onMounted(() => {
  window.addEventListener('folio-session-expired', handleExpired)
  const token = sessionStorage.getItem('folio_token')
  if (token) startSession(token, sessionStorage.getItem('folio_name') || '')
})
onUnmounted(() => {
  window.removeEventListener('folio-session-expired', handleExpired)
  clearTimeout(expiryTimer)
})

async function scrollToBottom() {
  await nextTick()
  if (conversation.value) conversation.value.scrollTop = conversation.value.scrollHeight
}

async function uploadFiles(event) {
  const files = Array.from(event.target.files)
  event.target.value = ''
  uploading.value = true
  error.value = ''
  for (const file of files) {
    const doc = { name: file.name, size: file.size, status: 'uploading' }
    documents.value.push(doc)
    const index = documents.value.length - 1
    try {
      const result = await uploadDocument(file)
      documents.value[index] = { ...doc, id: result.id, status: 'ready' }
    } catch (err) {
      documents.value[index].status = 'error'
      error.value = err.message
    }
  }
  uploading.value = false
}

async function sendQuestion(text = question.value) {
  const content = text.trim()
  if (!content || sending.value || conversationBusy.value || !readyDocuments.value.length) return
  const history = messages.value.map(({ role, content }) => ({ role, content }))
  messages.value.push({ role: 'user', content })
  question.value = ''
  sending.value = true
  error.value = ''
  scrollToBottom()
  try {
    const result = await askQuestion(content, readyDocuments.value.map(doc => doc.id), history)
    messages.value.push({ role: 'assistant', content: result.answer, sources: result.sources })
  } catch (err) {
    error.value = err.message
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

function handleEnter(event) {
  if (event.isComposing || event.shiftKey) return
  event.preventDefault()
  sendQuestion()
}

</script>

<template>
  <main v-if="!authenticated" class="login-page">
    <section class="login-card">
      <div class="login-brand"><span class="brand-mark">f.</span> folio</div>
      <span class="eyebrow">YOUR DOCUMENTS, CONNECTED.</span>
      <h1>欢迎回来</h1>
      <p class="login-intro">登录后继续使用你的知识工作台。</p>
      <form class="login-form" @submit.prevent="submitLogin">
        <label>用户名<input v-model="username" autocomplete="username" required /></label>
        <label>密码<input v-model="password" type="password" autocomplete="current-password" required /></label>
        <p v-if="loginError" class="error" role="alert">{{ loginError }}</p>
        <button type="submit" :disabled="loggingIn">{{ loggingIn ? '正在登录…' : '登录' }}</button>
      </form>
    </section>
  </main>
  <div v-else class="workspace">
    <aside class="sidebar">
      <a class="brand" href="./"><span class="brand-mark">f.</span> folio<span class="brand-tag">知识工作台</span></a>

      <section class="conversation-nav" aria-label="我的会话" :aria-busy="conversationBusy">
        <div class="sidebar-heading">
          <span>我的会话</span>
          <button class="clear-button" :disabled="conversationBusy || sending" @click="newConversation">＋ 新建</button>
        </div>
        <p v-if="conversationError" class="error" role="alert">{{ conversationError }}</p>
        <p v-if="conversationBusy" class="conversation-status" role="status">正在加载会话…</p>
        <p v-else-if="!conversations.length && !conversationError" class="conversation-status">还没有会话</p>
        <ul v-if="conversations.length" class="conversation-list">
          <li v-for="item in conversations" :key="item.id">
            <button
              class="conversation-button"
              :aria-current="item.id === activeConversation?.id ? 'true' : undefined"
              :disabled="conversationBusy || sending"
              @click="openConversation(item)"
            >{{ item.title }}</button>
          </li>
        </ul>
      </section>

      <div class="sidebar-heading"><span>我的文档</span><span class="count">{{ documents.filter(doc => doc.status !== 'error').length }}</span></div>
      <p class="sidebar-description">让知识有迹可循，让答案有所依据。</p>

      <label class="upload-zone" :class="{ busy: uploading }">
        <input type="file" multiple :disabled="uploading || loadingDocuments" @change="uploadFiles" />
        <span class="upload-icon" aria-hidden="true">↑</span>
        <strong>{{ uploading ? '正在上传文档…' : '点击上传文档' }}</strong>
        <span>支持一次选择多个文件</span>
      </label>

      <div v-if="loadingDocuments" class="documents-empty">正在加载文档…</div>
      <p v-else-if="documentsError" class="error" role="status">{{ documentsError }}</p>
      <div v-else-if="!documents.length" class="documents-empty">还没有文档<br /><span>上传后，就可以开始提问了</span></div>
      <ul v-else class="document-list">
        <li v-for="(doc, index) in documents" :key="index" class="document">
          <span class="file-icon" aria-hidden="true">▤</span>
          <div class="file-info"><strong :title="doc.name">{{ doc.name }}</strong><span>{{ doc.size == null ? '历史文档' : `${(doc.size / 1024).toFixed(1)} KB` }}</span></div>
          <span class="file-status" :class="doc.status">{{ { ready: '已上传', saved: '已保存', uploading: '上传中', error: '失败' }[doc.status] }}</span>
        </li>
      </ul>
      <div class="sidebar-footer"><span class="small-spark">✧</span><div><strong>基于你的文档回答</strong><p>检索相关内容，保留参考来源</p></div></div>
    </aside>

    <main class="main">
      <header class="topbar"><div><span class="status-dot"></span>{{ activeConversation?.title || '文档问答' }}<span class="topbar-note">RAG CHAT</span></div><div class="topbar-actions"><span>{{ username }}</span><button class="clear-button" @click="logout()">退出登录</button></div></header>

      <div ref="conversation" class="conversation" aria-live="polite" :aria-busy="sending || conversationBusy">
        <section v-if="!messages.length" class="welcome">
          <div class="welcome-icon" aria-hidden="true">✦</div>
          <span class="eyebrow">YOUR DOCUMENTS, CONNECTED.</span>
          <h1>和你的知识，聊一聊。</h1>
          <p>上传文档，提出问题。<br />从散落的信息里，找到有依据的答案。</p>
          <div class="suggestions"><button v-for="suggestion in suggestions" :key="suggestion" :disabled="!readyDocuments.length" @click="sendQuestion(suggestion)"><span>{{ suggestion }}</span><span aria-hidden="true">↗</span></button></div>
          <span class="welcome-hint">{{ readyDocuments.length ? '文档已就绪，试着问一个问题' : '从左侧上传第一份文档，开始探索' }}</span>
        </section>

        <div v-else class="messages">
          <article v-for="(message, index) in messages" :key="index" class="message" :class="message.role">
            <span class="avatar">{{ message.role === 'user' ? '你' : '✦' }}</span>
            <div class="message-body"><span class="message-author">{{ message.role === 'user' ? '你' : 'Folio' }}</span><div class="message-content">{{ message.content }}</div>
              <details v-if="message.sources?.length" class="sources"><summary>参考来源 · {{ message.sources.length }}</summary><div v-for="(source, sourceIndex) in message.sources" :key="sourceIndex" class="source"><strong>{{ sourceIndex + 1 }}. {{ source.name }}</strong><p>{{ source.content }}</p></div></details>
            </div>
          </article>
          <article v-if="sending" class="message assistant"><span class="avatar">✦</span><div class="message-body"><span class="message-author">Folio</span><p class="thinking">正在检索文档并生成回答<span>…</span></p></div></article>
        </div>
      </div>

      <div class="composer-area">
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <form class="composer" @submit.prevent="sendQuestion()">
          <textarea v-model="question" rows="2" aria-label="你的问题" :placeholder="readyDocuments.length ? '关于这些文档，你想了解什么？' : '先上传文档，再开始提问…'" :disabled="sending || !readyDocuments.length" @keydown.enter="handleEnter"></textarea>
          <div class="composer-bottom"><span><span class="context-dot"></span>{{ readyDocuments.length ? `参考 ${readyDocuments.length} 份文档` : '等待上传文档' }}</span><button type="submit" class="send-button" :disabled="sending || !question.trim() || !readyDocuments.length" aria-label="发送问题">↑</button></div>
        </form>
        <p class="composer-hint">Enter 发送 · Shift + Enter 换行<span>回答由 AI 生成，请结合原文核实</span></p>
      </div>
    </main>
  </div>
</template>
