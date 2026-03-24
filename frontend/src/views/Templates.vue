<template>
  <n-card title="模板管理">
    <template #header-extra>
      <n-space>
        <n-button @click="handleImport">
          导入
        </n-button>
        <n-button
          type="primary"
          :disabled="checkedRowKeys.length === 0"
          @click="handleExport"
        >
          导出 ({{ checkedRowKeys.length }})
        </n-button>
        <n-button type="primary" @click="handleCreate">
          新建模板
        </n-button>
      </n-space>
    </template>

    <n-data-table
      :columns="columns"
      :data="templates"
      :loading="loading"
      :bordered="false"
      :row-key="row => row.id"
      v-model:checked-row-keys="checkedRowKeys"
    />

    <!-- 新建/编辑模板对话框 -->
    <n-modal
      v-model:show="showModal"
      preset="card"
      title="模板编辑"
      :mask-closable="false"
      :closable="true"
      :style="isMaximized ? 'width: 90vw;' : 'width: 700px;'"
      @update:show="handleModalUpdate"
      @after-leave="handleAfterLeave"
    >
      <template #header-extra>
        <n-button quaternary size="small" @click="isMaximized = !isMaximized">
          <template #icon>
            <n-icon>
              <svg v-if="isMaximized" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                <path d="M5 16h3v3h2v-5H5v2zm3-8H5v2h5V5H8v3zm6 11h2v-3h3v-2h-5v5zm2-11V5h-2v5h5V8h-3z"/>
              </svg>
              <svg v-else xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                <path d="M3 3h18v18H3V3zm16 16V5H5v14h14z"/>
              </svg>
            </n-icon>
          </template>
        </n-button>
      </template>

      <!-- 基本信息 -->
      <n-space vertical style="margin-bottom: 16px">
        <n-form-item label="模板名称" required>
          <n-input v-model:value="formData.name" placeholder="请输入模板名称" />
        </n-form-item>
        <n-form-item label="描述">
          <n-input v-model:value="formData.description" placeholder="模板描述（可选）" />
        </n-form-item>
      </n-space>

      <!-- Tab 切换 -->
      <n-tabs v-model:value="activeTab" type="line">
        <n-tab-pane name="columns" tab="列定义">
          <n-form-item label="列定义" required>
            <n-space vertical style="width: 100%;">
              <n-space justify="space-between" style="width: 100%;">
                <n-button size="small" @click="addColumn">添加列</n-button>
                <n-button size="small" @click="toggleViewMode">
                  {{ viewMode === 'vertical' ? '横向预览' : '纵向编辑' }}
                </n-button>
              </n-space>

              <!-- 纵向列表模式 -->
              <div v-if="viewMode === 'vertical'" class="column-list" :class="{ 'is-dragging': dragIndex !== null }">
                <div
                  v-for="(col, index) in formData.columns"
                  :key="index"
                  class="column-row"
                  :class="{ 'dragging': dragIndex === index }"
                  draggable="true"
                  @dragstart="handleDragStart(index, $event)"
                  @dragover.prevent="handleDragOver(index, $event)"
                  @drop="handleDrop(index)"
                  @dragend="handleDragEnd"
                >
                  <span class="drag-handle">
                    <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor">
                      <path d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/>
                    </svg>
                  </span>
                  <n-input-number
                    :value="index + 1"
                    :min="1"
                    :max="formData.columns.length"
                    size="small"
                    :show-button="false"
                    style="width: 50px;"
                    @update:value="newPos => handlePositionChange(index, newPos)"
                  />
                  <n-input v-model:value="col.name" placeholder="列名" style="flex: 1;" />
                  <n-button size="small" :disabled="index === 0" @click="moveUp(index)">↑</n-button>
                  <n-button size="small" :disabled="index === formData.columns.length - 1" @click="moveDown(index)">↓</n-button>
                  <n-button size="small" type="error" @click="removeColumn(index)">删除</n-button>
                </div>
              </div>

              <!-- 横向表头模式 -->
              <div v-else class="column-preview">
                <div
                  ref="horizontalScrollRef"
                  class="excel-header"
                  :class="{ 'is-dragging': dragIndex !== null }"
                  @wheel="handleWheel"
                >
                  <div
                    v-for="(col, index) in formData.columns"
                    :key="index"
                    class="excel-cell"
                    :class="{ 'dragging': dragIndex === index }"
                    draggable="true"
                    @dragstart="handleDragStart(index, $event)"
                    @dragover.prevent="handleDragOver(index, $event)"
                    @drop="handleDrop(index)"
                    @dragend="handleDragEnd"
                  >
                    <div class="cell-content">
                      <span class="drag-handle">
                        <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor">
                          <path d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/>
                        </svg>
                      </span>
                      <n-input
                        v-model:value="col.name"
                        placeholder="列名"
                        size="small"
                        class="cell-input"
                      />
                      <n-button
                        size="tiny"
                        quaternary
                        type="error"
                        class="cell-delete"
                        @click="removeColumn(index)"
                      >
                        ×
                      </n-button>
                    </div>
                  </div>
                </div>
                <n-text depth="3" style="margin-top: 8px; display: block;">
                  共 {{ formData.columns.length }} 列，可拖拽调整顺序，滚轮横向滚动
                </n-text>
              </div>
            </n-space>
          </n-form-item>
        </n-tab-pane>

        <n-tab-pane name="rules" tab="识别规则">
          <n-space vertical>
            <!-- 分割级别 -->
            <n-card size="small" title="分割设置">
              <n-space align="center">
                <span>分割级别：</span>
                <n-input-number
                  v-model:value="formData.rules.splitLevel"
                  :min="1"
                  :max="5"
                  size="small"
                  style="width: 80px"
                />
                <n-text depth="3" style="font-size: 12px">
                  按该级别标题分割文档，每个标题生成一行
                </n-text>
              </n-space>
            </n-card>

            <!-- 字段映射 -->
            <n-card size="small" title="字段映射">
              <template #header-extra>
                <n-button size="small" @click="addFieldMapping">添加</n-button>
              </template>
              <n-space vertical>
                <n-space v-for="(fm, index) in formData.rules.fieldMappings" :key="index" align="center">
                  <n-tag type="info" size="small">L{{ fm.level }}</n-tag>
                  <span>→</span>
                  <n-input
                    v-model:value="fm.targetColumn"
                    placeholder="目标列名"
                    size="small"
                    style="width: 150px"
                  />
                  <n-button size="tiny" quaternary type="error" @click="removeFieldMapping(index)">×</n-button>
                </n-space>
                <n-text v-if="!formData.rules.fieldMappings?.length" depth="3">
                  将标题级别映射到 Excel 列
                </n-text>
              </n-space>
            </n-card>

            <!-- 字段提取 -->
            <n-card size="small" title="字段提取">
              <n-space vertical>
                <n-switch v-model:value="formData.rules.fieldExtraction.enabled">
                  <template #checked>启用</template>
                  <template #unchecked>禁用</template>
                </n-switch>
                <n-space v-if="formData.rules.fieldExtraction.enabled" align="center">
                  <span>按字段分割：</span>
                  <n-input
                    v-model:value="formData.rules.fieldExtraction.splitByField"
                    placeholder="问题位置"
                    size="small"
                    style="width: 150px"
                  />
                  <n-text depth="3" style="font-size: 12px">
                    按此字段分割内容，每个块生成一行
                  </n-text>
                </n-space>
              </n-space>
            </n-card>
          </n-space>
        </n-tab-pane>
      </n-tabs>

      <template #footer>
        <n-space justify="end">
          <n-button @click="handleClose">取消</n-button>
          <n-button type="primary" :loading="saving" @click="handleSave">保存</n-button>
        </n-space>
      </template>
    </n-modal>

    <!-- 隐藏的文件输入框 -->
    <input
      ref="fileInput"
      type="file"
      accept=".json"
      style="display: none;"
      @change="handleFileSelect"
    />
  </n-card>
</template>

<script setup>
import { ref, h, onMounted, watch } from 'vue'
import { useMessage, useDialog, NButton, NSpace } from 'naive-ui'
import { getTemplates, createTemplate, updateTemplate, deleteTemplate, exportTemplates, importTemplates } from '../api'

const message = useMessage()
const dialog = useDialog()
const templates = ref([])
const loading = ref(false)
const showModal = ref(false)
const saving = ref(false)
const editingId = ref(null)
const checkedRowKeys = ref([])
const fileInput = ref(null)
const horizontalScrollRef = ref(null)
const activeTab = ref('columns')

// 视图状态
const viewMode = ref('vertical')
const isMaximized = ref(false)

// 未保存状态追踪
const hasUnsavedChanges = ref(false)
const originalFormData = ref(null)

const defaultRules = {
  splitLevel: 2,
  fieldMappings: [],
  fieldExtraction: {
    enabled: false,
    splitByField: '问题位置'
  }
}

const defaultFormData = {
  name: '',
  description: '',
  columns: [
    { name: '序号' },
    { name: '问题描述' },
    { name: '发现时间' },
    { name: '状态' }
  ],
  rules: { ...defaultRules }
}

const formData = ref({
  ...defaultFormData,
  columns: [...defaultFormData.columns],
  rules: { ...defaultRules }
})

const columns = [
  { type: 'selection' },
  { title: 'ID', key: 'id', width: 60 },
  { title: '名称', key: 'name' },
  { title: '描述', key: 'description', ellipsis: { tooltip: true } },
  {
    title: '列数',
    key: 'columns',
    render: row => row.columns?.length || 0
  },
  {
    title: '规则',
    key: 'rules',
    render: row => row.rules?.fieldExtraction?.enabled ? '已配置' : '-'
  },
  {
    title: '更新时间',
    key: 'updated_at',
    render: row => row.updated_at ? new Date(row.updated_at).toLocaleString() : '-'
  },
  {
    title: '操作',
    key: 'actions',
    render: row => h(NSpace, null, {
      default: () => [
        h(NButton, { size: 'small', onClick: () => handleEdit(row) }, { default: () => '编辑' }),
        h(NButton, { size: 'small', type: 'error', onClick: () => handleDelete(row.id) }, { default: () => '删除' })
      ]
    })
  }
]

function saveOriginalSnapshot() {
  originalFormData.value = JSON.stringify(formData.value)
}

function resetForm() {
  formData.value = {
    ...defaultFormData,
    columns: defaultFormData.columns.map(c => ({ ...c })),
    rules: { ...defaultRules }
  }
  editingId.value = null
  hasUnsavedChanges.value = false
  originalFormData.value = null
  viewMode.value = 'vertical'
  activeTab.value = 'columns'
}

function clearDraft() {
  if (editingId.value) {
    localStorage.removeItem('template_draft_' + editingId.value)
  }
}

function loadFormDataFromRowRaw(row) {
  const columns = (row.columns?.length ? row.columns : [{ name: '问题描述' }]).map(c => ({
    name: c.name || c
  }))
  return {
    name: row.name,
    description: row.description || '',
    columns,
    rules: row.rules || { ...defaultRules }
  }
}

function toggleViewMode() {
  viewMode.value = viewMode.value === 'vertical' ? 'horizontal' : 'vertical'
}

// 拖拽排序
const dragIndex = ref(null)

function handleDragStart(index, event) {
  dragIndex.value = index
  event.dataTransfer.effectAllowed = 'move'
}

function handleDragOver(index, event) {
  event.dataTransfer.dropEffect = 'move'
}

function handleDrop(targetIndex) {
  if (dragIndex.value !== null && dragIndex.value !== targetIndex) {
    const cols = formData.value.columns
    const [removed] = cols.splice(dragIndex.value, 1)
    cols.splice(targetIndex, 0, removed)
  }
  dragIndex.value = null
}

function handleDragEnd() {
  dragIndex.value = null
}

function handlePositionChange(oldIndex, newPos) {
  if (newPos === null || newPos === undefined) return
  const newIndex = newPos - 1
  if (newIndex < 0 || newIndex >= formData.value.columns.length || newIndex === oldIndex) return
  const cols = formData.value.columns
  const [removed] = cols.splice(oldIndex, 1)
  cols.splice(newIndex, 0, removed)
}

function handleWheel(event) {
  const el = horizontalScrollRef.value
  if (!el) return
  if (el.scrollWidth <= el.clientWidth) return
  event.preventDefault()
  el.scrollLeft += event.deltaY
}

function addColumn() {
  formData.value.columns.push({ name: '' })
}

function removeColumn(index) {
  formData.value.columns.splice(index, 1)
}

function moveUp(index) {
  if (index > 0) {
    const cols = formData.value.columns
    ;[cols[index - 1], cols[index]] = [cols[index], cols[index - 1]]
  }
}

function moveDown(index) {
  const cols = formData.value.columns
  if (index < cols.length - 1) {
    ;[cols[index], cols[index + 1]] = [cols[index + 1], cols[index]]
  }
}

// 字段映射操作
function addFieldMapping() {
  if (!formData.value.rules.fieldMappings) {
    formData.value.rules.fieldMappings = []
  }
  const maxLevel = Math.max(0, ...formData.value.rules.fieldMappings.map(m => m.level))
  formData.value.rules.fieldMappings.push({
    level: maxLevel + 1,
    targetColumn: ''
  })
}

function removeFieldMapping(index) {
  formData.value.rules.fieldMappings.splice(index, 1)
}

function handleCreate() {
  resetForm()
  showModal.value = true
}

function handleEdit(row) {
  editingId.value = row.id
  const currentData = loadFormDataFromRowRaw(row)

  const draftStr = localStorage.getItem('template_draft_' + row.id)
  if (draftStr) {
    const draft = JSON.parse(draftStr)
    if (JSON.stringify(draft) !== JSON.stringify(currentData)) {
      formData.value = draft
      message.info('检测到未保存的草稿，已自动恢复', { duration: 3000 })
    } else {
      localStorage.removeItem('template_draft_' + row.id)
      formData.value = currentData
    }
  } else {
    formData.value = currentData
  }

  saveOriginalSnapshot()
  viewMode.value = 'vertical'
  activeTab.value = 'columns'
  showModal.value = true
}

function handleClose() {
  if (!hasUnsavedChanges.value) {
    showModal.value = false
    return
  }

  dialog.warning({
    title: '确认离开',
    content: '有未保存的更改，确定要离开吗？',
    positiveText: '离开',
    negativeText: '取消',
    onPositiveClick: () => {
      showModal.value = false
    }
  })
}

function handleModalUpdate(value) {
  if (!value) {
    handleClose()
  }
}

function handleAfterLeave() {
  resetForm()
}

async function handleSave() {
  if (!formData.value.name.trim()) {
    message.error('请输入模板名称')
    return
  }

  const columns = formData.value.columns
    .filter(c => c.name.trim())
    .map((c, index) => ({ name: c.name, order: index + 1 }))

  if (columns.length === 0) {
    message.error('请至少添加一个列')
    return
  }

  saving.value = true
  try {
    const data = {
      name: formData.value.name,
      description: formData.value.description,
      columns,
      rules: formData.value.rules
    }
    if (editingId.value) {
      await updateTemplate(editingId.value, data)
      message.success('更新成功')
      clearDraft()
    } else {
      await createTemplate(data)
      message.success('创建成功')
    }
    hasUnsavedChanges.value = false
    showModal.value = false
    await loadTemplates()
  } catch (err) {
    message.error('保存失败: ' + (err.response?.data?.error || err.message))
  } finally {
    saving.value = false
  }
}

async function handleDelete(id) {
  try {
    await deleteTemplate(id)
    localStorage.removeItem('template_draft_' + id)
    message.success('删除成功')
    await loadTemplates()
  } catch (err) {
    message.error('删除失败: ' + (err.response?.data?.error || err.message))
  }
}

async function handleExport() {
  if (checkedRowKeys.value.length === 0) {
    message.warning('请选择要导出的模板')
    return
  }

  try {
    const blob = await exportTemplates(checkedRowKeys.value)
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'templates.json'
    a.click()
    window.URL.revokeObjectURL(url)
    message.success('导出成功')
  } catch (err) {
    message.error('导出失败: ' + (err.response?.data?.error || err.message))
  }
}

function handleImport() {
  fileInput.value.click()
}

async function handleFileSelect(event) {
  const file = event.target.files[0]
  if (!file) return

  const formDataObj = new FormData()
  formDataObj.append('file', file)

  try {
    const result = await importTemplates(formDataObj)
    message.success(result.message)
    await loadTemplates()
  } catch (err) {
    message.error('导入失败: ' + (err.response?.data?.error || err.message))
  } finally {
    event.target.value = ''
  }
}

async function loadTemplates() {
  loading.value = true
  try {
    const data = await getTemplates()
    templates.value = data.sort((a, b) => a.id - b.id)
  } catch (err) {
    message.error('加载模板失败')
  } finally {
    loading.value = false
  }
}

watch(formData, () => {
  if (originalFormData.value) {
    hasUnsavedChanges.value = JSON.stringify(formData.value) !== originalFormData.value
  }
}, { deep: true })

watch(formData, (val) => {
  if (showModal.value && editingId.value) {
    localStorage.setItem('template_draft_' + editingId.value, JSON.stringify(val))
  }
}, { deep: true })

onMounted(() => {
  loadTemplates()
})
</script>

<style scoped>
.column-list {
  position: relative;
}

.column-list.is-dragging {
  cursor: grabbing;
}

.column-list.is-dragging * {
  cursor: grabbing !important;
}

.column-list .column-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
  padding: 4px;
  border-radius: 4px;
  transition: background 0.2s;
}

.column-list .column-row:hover {
  background: #f5f5f5;
}

.column-list .column-row.dragging {
  opacity: 0.5;
  background: #e0e0e0;
}

.column-list .drag-handle {
  color: #999;
  cursor: grab;
  flex-shrink: 0;
}

.column-preview .excel-header {
  display: flex;
  border: 1px solid #e0e0e0;
  border-radius: 4px;
  overflow-x: auto;
  gap: 0;
}

.column-preview .excel-header.is-dragging {
  cursor: grabbing;
}

.column-preview .excel-header.is-dragging * {
  cursor: grabbing !important;
}

.column-preview .excel-cell {
  min-width: 120px;
  border-right: 1px solid #e0e0e0;
  background: #fafafa;
  transition: all 0.2s;
}

.column-preview .excel-cell:hover {
  background: #f0f0f0;
}

.column-preview .excel-cell.dragging {
  opacity: 0.5;
  background: #e0e0e0;
}

.column-preview .excel-cell:last-child {
  border-right: none;
}

.column-preview .cell-content {
  display: flex;
  align-items: center;
  padding: 4px;
  gap: 4px;
}

.column-preview .drag-handle {
  color: #999;
  cursor: grab;
  flex-shrink: 0;
}

.column-preview .cell-input {
  flex: 1;
}

.column-preview .cell-delete {
  opacity: 0;
  transition: opacity 0.2s;
}

.column-preview .excel-cell:hover .cell-delete {
  opacity: 1;
}
</style>
