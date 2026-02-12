<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatDotRound } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import type { Message } from '@/types'

const userStore = useUserStore()
const messages = ref<Message[]>([])
const loading = ref(false)
const inputMessage = ref('')
const messagesContainer = ref<HTMLElement | null>(null)
const sending = ref(false)

// 获取历史消息
const fetchHistory = async () => {
  loading.value = true
  try {
    // TODO: 调用 API 获取历史消息
    // const response = await studentApi.getTutorHistory()
    // messages.value = response.data
    messages.value = []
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
  inputMessage.value = ''

  // 滚动到底部
  await nextTick()
  scrollToBottom()

  // 发送到后端
  sending.value = true
  try {
    // TODO: 调用 API 发送消息
    // const response = await studentApi.sendTutorMessage(content)
    // 添加 AI 回复
    // const aiMessage: Message = {
    //   id: Date.now() + 1,
    //   role: 'assistant',
    //   content: response.data.reply,
    //   timestamp: new Date().toISOString()
    // }
    // messages.value.push(aiMessage)

    // 模拟 AI 回复（实际应从 API 获取）
    setTimeout(() => {
      const aiMessage: Message = {
        id: Date.now() + 1,
        role: 'assistant',
        content: '这是一条模拟的 AI 回复。实际应该从后端 API 获取真实的 AI 助教回复。',
        timestamp: new Date().toISOString()
      }
      messages.value.push(aiMessage)
      nextTick(() => scrollToBottom())
      sending.value = false
    }, 1000)
  } catch (error) {
    ElMessage.error('发送消息失败')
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
            <div class="message-text">{{ message.content }}</div>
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
</style>
