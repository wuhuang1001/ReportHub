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
import { useMessage, useDialog, NButton, NTag, NSpace } from 'naive-ui'
import { getHistory, importToShared } from '../api'

const message = useMessage()
const dialog = useDialog()
const records = ref([])
const loading = ref(false)
const shareDocName = ref('')

const columns = [
  { title: 'ID', key: 'id', width: 60 },
  { title: '模板', key: 'template_name', render: row => row.template_name || '-' },
  {
    title: '输入文件',
    key: 'input_files',
    render: row => row.input_files?.join(', ') || '-'
  },
  {
    title: '输出文件',
    key: 'output_files',
    render: row => {
      if (!row.output_files?.length) return '-'
      return row.output_files.map(f => f.output_name).join(', ')
    }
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
      return h(NSpace, { size: 'small' }, {
        default: () => row.output_files.flatMap(file => {
          const hasImages = file.images?.length > 0
          const buttons = [
            h(NButton, {
              size: 'small',
              onClick: () => downloadFile(file.output_name, false)
            }, { default: () => '下载Excel' })
          ]
          // 只对有图片的文件显示ZIP下载按钮
          if (hasImages) {
            buttons.push(h(NButton, {
              size: 'small',
              type: 'primary',
              onClick: () => downloadFile(file.output_name, true)
            }, { default: () => '下载ZIP' }))
          }
          buttons.push(h(NButton, {
            size: 'small',
            type: 'info',
            onClick: () => shareFile(file.output_name)
          }, { default: () => '共享' }))
          return buttons
        })
      })
    }
  }
]

function downloadFile(filename, pack = false) {
  const url = pack ? `/api/download/${filename}?pack=true` : `/api/download/${filename}`
  window.open(url, '_blank')
}

async function shareFile(filename) {
  shareDocName.value = filename.replace('.xlsx', '')

  dialog.create({
    title: '共享文档',
    content: () => h('div', [
      h('p', { style: 'margin-bottom: 8px' }, '输入共享文档名称：'),
      h('input', {
        type: 'text',
        style: 'width: 100%; padding: 8px 12px; border: 1px solid #e0e0e6; border-radius: 3px; outline: none;',
        placeholder: '文档名称',
        value: shareDocName.value,
        onInput: (e) => { shareDocName.value = e.target.value }
      })
    ]),
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      if (!shareDocName.value.trim()) {
        message.warning('名称不能为空')
        return false
      }
      try {
        await importToShared(filename, shareDocName.value.trim())
        message.success('已添加到共享文档，可在"共享文档"页面查看')
      } catch (err) {
        message.error('操作失败: ' + (err.response?.data?.error || err.message))
        return false
      }
    }
  })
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
