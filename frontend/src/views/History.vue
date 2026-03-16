<template>
  <n-card title="历史记录">
    <n-data-table
      :columns="columns"
      :data="records"
      :loading="loading"
      :bordered="false"
    />
  </n-card>
</template>

<script setup>
import { ref, h, onMounted } from 'vue'
import { useMessage, NButton, NTag, NSpace } from 'naive-ui'
import { getHistory } from '../api'

const message = useMessage()
const records = ref([])
const loading = ref(false)

const columns = [
  { title: 'ID', key: 'id', width: 60 },
  { title: '模板', key: 'template_name', render: row => row.template_name || '-' },
  {
    title: '输入文件',
    key: 'input_files',
    render: row => row.input_files?.join(', ') || '-'
  },
  {
    title: '状态',
    key: 'status',
    render: row => h(NTag, {
      type: row.status === 'success' ? 'success' : row.status === 'failed' ? 'error' : 'warning'
    }, { default: () => row.status === 'success' ? '成功' : row.status === 'failed' ? '失败' : '处理中' })
  },
  {
    title: '创建时间',
    key: 'created_at',
    render: row => row.created_at ? new Date(row.created_at).toLocaleString() : '-'
  },
  {
    title: '操作',
    key: 'actions',
    render: row => {
      if (row.status !== 'success' || !row.output_files?.length) return '-'
      return h(NSpace, null, {
        default: () => row.output_files.map(file =>
          h(NButton, {
            size: 'small',
            onClick: () => downloadFile(file.output_name)
          }, { default: () => `下载 ${file.output_name}` })
        )
      })
    }
  }
]

function downloadFile(filename) {
  window.open(`/api/download/${filename}`, '_blank')
}

async function loadHistory() {
  loading.value = true
  try {
    records.value = await getHistory()
  } catch (err) {
    message.error('加载历史记录失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadHistory()
})
</script>
