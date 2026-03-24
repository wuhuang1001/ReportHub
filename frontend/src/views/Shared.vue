<template>
  <div class="shared-container">
    <n-card title="共享文档">
      <template #header-extra>
        <n-text depth="3">多人协作编辑问题单</n-text>
      </template>

      <!-- 文档列表 -->
      <n-data-table
        :columns="columns"
        :data="documents"
        :loading="loading"
        :bordered="false"
      />
    </n-card>

    <!-- 编辑弹窗 -->
    <n-modal v-model:show="showEditor" preset="card" style="width: 95%; max-width: 1400px" :title="currentDoc?.name">
      <template #header-extra>
        <n-space align="center">
          <n-tag v-if="hasLock" type="success" size="small">编辑中</n-tag>
          <n-tag v-else type="warning" size="small">只读</n-tag>
        </n-space>
      </template>

      <!-- 协作提示 -->
      <n-alert v-if="!hasLock" type="warning" style="margin-bottom: 16px">
        文档正在被 {{ lockInfo.lockedBy }} 编辑，当前为只读模式
      </n-alert>

      <!-- 工具栏 -->
      <n-space style="margin-bottom: 16px">
        <n-button v-if="hasLock" type="primary" @click="addNewRow">
          添加行
        </n-button>
        <n-button v-if="hasLock" @click="deleteSelectedRow" :disabled="selectedRowIndex === null">
          删除选中行
        </n-button>
      </n-space>

      <!-- 表格编辑器 -->
      <n-data-table
        :columns="tableColumns"
        :data="tableRows"
        :bordered="true"
        :single-line="false"
        size="small"
        :max-height="450"
        :scroll-x="1200"
        :row-key="(row, index) => index"
        :checked-row-keys="selectedRowIndex !== null ? [selectedRowIndex] : []"
        @update:checked-row-keys="handleRowSelect"
      />

      <template #footer>
        <n-space justify="space-between">
          <n-text depth="3">共 {{ tableRows.length }} 条记录</n-text>
          <n-space>
            <n-button @click="closeEditor">关闭</n-button>
            <n-button v-if="hasLock" @click="releaseLock">释放编辑权</n-button>
            <n-button v-if="hasLock" type="primary" @click="saveDocument" :loading="saving">
              保存
            </n-button>
          </n-space>
        </n-space>
      </template>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, h, computed, onMounted, onUnmounted } from 'vue'
import { useMessage, useDialog, NButton, NTag, NSpace, NInput, NCheckbox } from 'naive-ui'
import {
  listSharedDocuments,
  getSharedDocument,
  saveSharedDocument,
  releaseDocumentLock,
  deleteSharedDocument,
  addRowToDocument,
  deleteRowFromDocument,
  getSharedExportUrl
} from '../api'

const message = useMessage()
const dialog = useDialog()
const documents = ref([])
const loading = ref(false)
const showEditor = ref(false)
const currentDoc = ref(null)
const tableColumns = ref([])
const tableRows = ref([])
const originalColumns = ref([])
const hasLock = ref(false)
const lockInfo = ref({ locked: false, lockedBy: '' })
const saving = ref(false)
const selectedRowIndex = ref(null)

// 文档列表列定义
const columns = [
  { title: 'ID', key: 'id', width: 60 },
  { title: '名称', key: 'name', ellipsis: { tooltip: true } },
  { title: '原始文件', key: 'original_filename', ellipsis: { tooltip: true } },
  { title: '创建者', key: 'created_by', width: 120 },
  {
    title: '状态',
    key: 'status',
    width: 150,
    render: row => h(NTag, {
      type: row.locked ? 'warning' : 'success',
      size: 'small'
    }, { default: () => row.locked ? `${row.locked_by} 编辑中` : '可用' })
  },
  {
    title: '更新时间',
    key: 'updated_at',
    width: 180,
    render: row => row.updated_at ? new Date(row.updated_at).toLocaleString() : '-'
  },
  {
    title: '操作',
    key: 'actions',
    width: 220,
    render: row => h(NSpace, { size: 'small' }, {
      default: () => [
        h(NButton, {
          size: 'small',
          type: 'primary',
          onClick: () => openDocument(row)
        }, { default: () => '编辑' }),
        h(NButton, {
          size: 'small',
          onClick: () => exportDocument(row)
        }, { default: () => '导出' }),
        h(NButton, {
          size: 'small',
          onClick: () => deleteDocument(row)
        }, { default: () => '删除' })
      ]
    })
  }
]

// 加载文档列表
async function loadDocuments() {
  loading.value = true
  try {
    documents.value = await listSharedDocuments()
  } catch (err) {
    message.error('加载失败: ' + (err.response?.data?.error || err.message))
  } finally {
    loading.value = false
  }
}

// 打开文档
async function openDocument(doc) {
  currentDoc.value = doc
  selectedRowIndex.value = null

  try {
    const res = await getSharedDocument(doc.id)

    if (!res.success) {
      // 被锁定
      lockInfo.value = {
        locked: true,
        lockedBy: res.locked_by
      }
      hasLock.value = false

      // 仍然打开，但只读模式
      const sheet = res.content?.sheets?.[0]
      if (sheet) {
        originalColumns.value = sheet.columns
        tableRows.value = sheet.rows
        buildTableColumns(sheet.columns, false)
      }

      showEditor.value = true
      message.warning(res.message || '文档正在被其他人编辑')
      return
    }

    // 获取锁成功
    hasLock.value = res.has_lock
    lockInfo.value = { locked: false, lockedBy: '' }

    // 解析表格数据
    const sheet = res.content.sheets[0]
    originalColumns.value = sheet.columns
    tableRows.value = sheet.rows
    buildTableColumns(sheet.columns, true)

    showEditor.value = true
  } catch (err) {
    // 处理 423 锁定状态
    if (err.response?.status === 423) {
      const data = err.response.data
      lockInfo.value = {
        locked: true,
        lockedBy: data.locked_by
      }
      hasLock.value = false
      message.warning(data.message || '文档正在被其他人编辑')
      showEditor.value = true
      return
    }
    message.error('打开文档失败: ' + (err.response?.data?.error || err.message))
  }
}

// 构建表格列
function buildTableColumns(columns, editable) {
  tableColumns.value = columns.map((col, idx) => ({
    title: col,
    key: col,
    width: Math.max(100, col.length * 20),
    ellipsis: { tooltip: true },
    render: (row, rowIndex) => {
      if (editable && hasLock.value && col !== '序号') {
        return h(NInput, {
          value: row[col],
          size: 'small',
          placeholder: '请输入',
          onUpdateValue: (val) => {
            tableRows.value[rowIndex][col] = val
          }
        })
      }
      return row[col]
    }
  }))
}

// 保存文档
async function saveDocument() {
  saving.value = true
  try {
    await saveSharedDocument(currentDoc.value.id, {
      rows: tableRows.value,
      release_lock: false
    })
    message.success('保存成功')

    // 刷新列表
    loadDocuments()
  } catch (err) {
    message.error('保存失败: ' + (err.response?.data?.error || err.message))
  } finally {
    saving.value = false
  }
}

// 释放锁
async function releaseLock() {
  try {
    await releaseDocumentLock(currentDoc.value.id)
    hasLock.value = false
    message.success('已释放编辑权')

    // 重新构建只读列
    buildTableColumns(originalColumns.value, false)
  } catch (err) {
    message.error('操作失败')
  }
}

// 关闭编辑器
function closeEditor() {
  // 如果有锁，提示用户
  if (hasLock.value) {
    dialog.warning({
      title: '确认关闭',
      content: '关闭将释放编辑权，确定关闭？',
      positiveText: '确定',
      negativeText: '取消',
      onPositiveClick: () => {
        releaseLock()
        showEditor.value = false
      }
    })
  } else {
    showEditor.value = false
  }
}

// 导出文档
function exportDocument(doc) {
  const url = getSharedExportUrl(doc.id)
  window.open(url, '_blank')
}

// 删除文档
function deleteDocument(doc) {
  dialog.warning({
    title: '确认删除',
    content: `确定删除 "${doc.name}"？此操作不可恢复。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteSharedDocument(doc.id)
        message.success('删除成功')
        loadDocuments()
      } catch (err) {
        message.error('删除失败: ' + (err.response?.data?.error || err.message))
      }
    }
  })
}

// 添加新行
function addNewRow() {
  const newRow = {}
  originalColumns.value.forEach(col => {
    if (col === '序号') {
      newRow[col] = tableRows.value.length + 1
    } else {
      newRow[col] = ''
    }
  })
  tableRows.value.push(newRow)
  message.info('已添加新行，请编辑后保存')
}

// 选中行
function handleRowSelect(keys) {
  selectedRowIndex.value = keys.length > 0 ? keys[0] : null
}

// 删除选中行
function deleteSelectedRow() {
  if (selectedRowIndex.value === null) {
    message.warning('请先选择要删除的行')
    return
  }

  dialog.warning({
    title: '确认删除',
    content: '确定删除选中行？',
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: () => {
      // 直接从本地数据删除
      tableRows.value.splice(selectedRowIndex.value, 1)
      selectedRowIndex.value = null

      // 更新序号
      tableRows.value.forEach((row, idx) => {
        if ('序号' in row) {
          row['序号'] = idx + 1
        }
      })

      message.info('已删除，请保存以生效')
    }
  })
}

onMounted(() => {
  loadDocuments()
})

// 页面离开时释放锁
onUnmounted(() => {
  if (hasLock.value && currentDoc.value) {
    releaseDocumentLock(currentDoc.value.id)
  }
})
</script>

<style scoped>
.shared-container {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}
</style>
