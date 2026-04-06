<script setup lang="ts">
import { ref, onMounted, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatDotRound } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import type { Message } from '@/types'
import MarkdownIt from 'markdown-it'

const userStore = useUserStore()
const messages = ref<Message[]>([])
const loading = ref(false)
const inputMessage = ref('')
const messagesContainer = ref<HTMLElement | null>(null)
const sending = ref(false)

// Markdown解析器
const md = new MarkdownIt()

// LocalStorage key
const TUTOR_MESSAGES_KEY = 'tutor_messages'

// 保存消息到本地存储
const saveMessages = () => {
  try {
    localStorage.setItem(TUTOR_MESSAGES_KEY, JSON.stringify(messages.value))
  } catch (error) {
    console.error('保存消息失败:', error)
  }
}

// 获取历史消息
const fetchHistory = async () => {
  loading.value = true
  try {
    // 从浏览器本地存储获取历史消息
    const stored = localStorage.getItem(TUTOR_MESSAGES_KEY)
    if (stored) {
      messages.value = JSON.parse(stored)
    }
  } catch (error) {
    ElMessage.error('获取历史记录失败')
  } finally {
    loading.value = false
  }
}

// 发送消息
const sendMessage = async () => {
  const content = inputMessage.value.trim()
  if (!content || sending.value) {
    return
  }

  // 添加用户消息
  const userMessage: Message = {
    id: Date.now(),
    role: 'user',
    content,
    timestamp: new Date().toISOString()
  }
  messages.value.push(userMessage)
  saveMessages()
  inputMessage.value = ''

  // 滚动到底部
  await nextTick()
  scrollToBottom()

  // 发送到AI API
  sending.value = true
  try {
    // 调用阿里云通义千问API
    const response = await fetch('https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer YOUR_DASHSCOPE_API_KEY'
      },
      body: JSON.stringify({
        model: 'qwen3.5-flash',
        messages: [
          { role: 'system', content: '你是一位专业的学习助教，擅长帮助学生解答学习中遇到的各种问题。请用简洁、友好的语言回答问题，并在适当的时候提供详细的解释。' },
          ...messages.value.filter(m => m.role === 'user' || m.role === 'assistant').map(m => ({
            role: m.role,
            content: m.content
          }))
        ]
      })
    })

    if (!response.ok) {
      throw new Error(`API请求失败: ${response.status}`)
    }

    const data = await response.json()
    const aiContent = data.choices[0]?.message?.content || '抱歉，我暂时无法回答这个问题。'

    // 添加 AI 回复
    const aiMessage: Message = {
      id: Date.now() + 1,
      role: 'assistant',
      content: aiContent,
      timestamp: new Date().toISOString()
    }
    messages.value.push(aiMessage)
    saveMessages()

    nextTick(() => scrollToBottom())
  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败，请稍后重试')
  } finally {
    sending.value = false
  }
}

// 格式化时间
const formatTime = (timestamp: string) => {
  const date = new Date(timestamp)
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${hours}:${minutes}`
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 按回车发送
const handleKeyPress = (event: KeyboardEvent) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    sendMessage()
  }
}

// 渲染Markdown内容
const renderMarkdown = (content: string) => {
  return md.render(content)
}

onMounted(() => {
  fetchHistory()
})
</script>

<template>
  <div class="tutor-view">
    <!-- 页面标题区域 -->
    <div class="page-header">
      <h2 class="page-title">AI助教</h2>
      <div class="header-info">
        <el-icon class="header-icon"><ChatDotRound /></el-icon>
        <span class="header-desc">智能学习助手，随时为您答疑解惑</span>
      </div>
    </div>

    <!-- 聊天区域 -->
    <div class="chat-container">
      <!-- 消息列表 -->
      <div
        ref="messagesContainer"
        v-loading="loading"
        class="messages-container"
      >
        <div v-if="messages.length === 0 && !loading" class="empty-state">
          <el-empty description="暂无聊天记录，开始与 AI 助教对话吧" />
        </div>

        <div
          v-for="message in messages"
          :key="message.id"
          :class="['message-item', `message-${message.role}`]"
        >
          <div class="message-avatar">
            <el-avatar v-if="message.role === 'assistant'" :size="36">
              <el-icon><ChatDotRound /></el-icon>
            </el-avatar>
            <el-avatar v-else :size="36">
              {{ userStore.userInfo?.name?.[0] || 'U' }}
            </el-avatar>
          </div>
          <div class="message-content">
            <div class="message-header">
              <span class="message-sender">
                {{ message.role === 'assistant' ? 'AI助教' : '我' }}
              </span>
              <span class="message-time">{{ formatTime(message.timestamp) }}</span>
            </div>
            <div
              class="message-text"
              :class="{ 'markdown-content': message.role === 'assistant' }"
              v-html="message.role === 'assistant' ? renderMarkdown(message.content) : message.content"
            ></div>
          </div>
        </div>

        <!-- 加载中提示 -->
        <div v-if="sending" class="message-item message-assistant loading-message">
          <div class="message-avatar">
            <el-avatar :size="36">
              <el-icon><ChatDotRound /></el-icon>
            </el-avatar>
          </div>
          <div class="message-content">
            <div class="message-text">
              <span class="loading-dots"></span>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <div class="input-wrapper">
          <el-input
            v-model="inputMessage"
            type="textarea"
            :rows="3"
            placeholder="请输入您的问题...（Shift+Enter 换行，Enter 发送）"
            @keypress="handleKeyPress"
            :disabled="sending"
            class="message-input"
          />
          <el-button
            type="primary"
            :icon="ChatDotRound"
            :loading="sending"
            :disabled="!inputMessage.trim() || sending"
            @click="sendMessage"
            class="send-button"
          >
            发送
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tutor-view {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.page-header {
  margin-bottom: 16px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #333333;
  margin: 0 0 8px 0;
}

.header-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-icon {
  color: #409eff;
  font-size: 18px;
}

.header-desc {
  font-size: 14px;
  color: #909399;
}

.chat-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0.08);
  overflow: hidden;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.message-item {
  display: flex;
  gap: 12px;
  max-width: 80%;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-item.message-user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.message-item.message-assistant {
  align-self: flex-start;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.message-sender {
  font-size: 12px;
  font-weight: 500;
  color: #606266;
}

.message-time {
  font-size: 12px;
  color: #909399;
}

.message-text {
  padding: 10px 14px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.6;
  color: #333333;
  word-break: break-word;
}

.message-user .message-text {
  background: #409eff;
  color: white;
}

.message-assistant .message-text {
  background: #f5f7fa;
  color: #333333;
  border: 1px solid #e0e0e0;
}

.loading-message {
  opacity: 0.7;
}

.loading-dots {
  display: inline-block;
  width: 40px;
  height: 14px;
}

.loading-dots::after {
  content: '...';
  animation: dots 1.5s steps(4, end) infinite;
}

@keyframes dots {
  0%, 20% {
    content: '';
  }
  40% {
    content: '.';
  }
  60% {
    content: '..';
  }
  80%, 100% {
    content: '...';
  }
}

.input-area {
  padding: 16px;
  border-top: 1px solid #e0e0e0;
  background: #fafafa;
}

.input-wrapper {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.message-input {
  flex: 1;
}

.message-input :deep(.el-textarea__inner) {
  resize: none;
  border-radius: 8px;
  font-size: 14px;
}

.send-button {
  height: auto;
  padding: 10px 24px;
}

/* 自定义滚动条 */
.messages-container::-webkit-scrollbar {
  width: 6px;
}

.messages-container::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.messages-container::-webkit-scrollbar-track {
  background: transparent;
}

/* Markdown内容样式 */
.markdown-content {
  line-height: 1.8;
}

.markdown-content h1,
.markdown-content h2,
.markdown-content h3,
.markdown-content h4,
.markdown-content h5,
.markdown-content h6 {
  margin: 12px 0 8px 0;
  font-weight: 600;
  line-height: 1.4;
}

.markdown-content h1 {
  font-size: 1.5em;
}

.markdown-content h2 {
  font-size: 1.3em;
}

.markdown-content h3 {
  font-size: 1.15em;
}

.markdown-content p {
  margin: 8px 0;
}

.markdown-content ul,
.markdown-content ol {
  margin: 8px 0;
  padding-left: 24px;
}

.markdown-content li {
  margin: 4px 0;
}

.markdown-content code {
  background: rgba(0, 0, 0, 0.06);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
}

.markdown-content pre {
  background: rgba(0, 0, 0, 0.06);
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 8px 0;
}

.markdown-content pre code {
  background: transparent;
  padding: 0;
}

.markdown-content blockquote {
  border-left: 4px solid #409eff;
  padding-left: 12px;
  margin: 8px 0;
  color: #606266;
  font-style: italic;
}

.markdown-content a {
  color: #409eff;
  text-decoration: none;
}

.markdown-content a:hover {
  text-decoration: underline;
}

.markdown-content table {
  border-collapse: collapse;
  width: 100%;
  margin: 8px 0;
}

.markdown-content th,
.markdown-content td {
  border: 1px solid #e0e0e0;
  padding: 8px 12px;
  text-align: left;
}

.markdown-content th {
  background: #f5f7fa;
  font-weight: 600;
}

.markdown-content hr {
  border: none;
  border-top: 1px solid #e0e0e0;
  margin: 12px 0;
}

.markdown-content strong {
  font-weight: 600;
}

.markdown-content em {
  font-style: italic;
}
</style>
