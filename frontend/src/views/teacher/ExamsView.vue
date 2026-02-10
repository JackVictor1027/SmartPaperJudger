<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { teacherApi } from '@/api'
import type { Exam } from '@/types'
import { Plus, Edit, Delete, View } from '@element-plus/icons-vue'

const router = useRouter()

const exams = ref<Exam[]>([])
const loading = ref(false)
const pagination = ref({
  page: 1,
  pageSize: 10,
  total: 0
})

const fetchExams = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getExams({
      page: pagination.value.page,
      page_size: pagination.value.pageSize
    })
    exams.value = response.items || []
    pagination.value.total = response.total || 0
  } catch (error) {
    console.error('获取考试列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  router.push('/teacher/exams/create')
}

const handleEdit = (exam: Exam) => {
  router.push(`/teacher/exams/${exam.id}`)
}

const handleDelete = async (exam: Exam) => {
  try {
    await teacherApi.deleteExam(exam.id)
    fetchExams()
  } catch (error) {
    console.error('删除考试失败:', error)
  }
}

const handlePageChange = (page: number) => {
  pagination.value.page = page
  fetchExams()
}

onMounted(() => {
  fetchExams()
})
</script>

<template>
  <div class="exams-page">
    <div class="page-header">
      <h1>考试管理</h1>
      <el-button type="primary" :icon="Plus" @click="handleCreate">
        创建考试
      </el-button>
    </div>

    <el-card shadow="hover">
      <el-table v-loading="loading" :data="exams" stripe>
        <el-table-column prop="title" label="考试名称" min-width="200" />
        <el-table-column prop="description" label="描述" min-width="250" show-overflow-tooltip />
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ new Date(row.start_time).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="end_time" label="结束时间" width="180">
          <template #default="{ row }">
            {{ new Date(row.end_time).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="duration" label="时长(分钟)" width="120" />
        <el-table-column prop="total_points" label="总分" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'published' ? 'success' : 'info'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              :icon="View"
              size="small"
              @click="handleEdit(row)"
            >
              查看
            </el-button>
            <el-button
              type="warning"
              :icon="Edit"
              size="small"
              @click="handleEdit(row)"
            >
              编辑
            </el-button>
            <el-button
              type="danger"
              :icon="Delete"
              size="small"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          :page-size="pagination.pageSize"
          :total="pagination.total"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.exams-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  color: #333;
  margin: 0;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
