<template>
  <div class="preview-container">
    <!-- 步骤指示器 -->
    <n-steps :current="currentStep" style="margin-bottom: 20px">
      <n-step title="上传文档" />
      <n-step title="识别配置" />
      <n-step title="预览结果" />
      <n-step title="字段映射" />
    </n-steps>

    <!-- Step 1: 上传文档 -->
    <n-card v-if="currentStep === 1" title="上传文档">
      <n-upload
        :custom-request="handleUpload"
        :show-file-list="true"
        accept=".docx,.doc"
        :max="1"
      >
        <n-upload-dragger>
          <div style="margin-bottom: 12px">
            <n-icon size="48" :depth="3">
              <DocumentTextOutline />
            </n-icon>
          </div>
          <n-text style="font-size: 16px">点击或拖拽文件到此区域上传</n-text>
          <n-p depth="3">仅支持 .docx, .doc 格式</n-p>
        </n-upload-dragger>
      </n-upload>

      <n-space justify="end" style="margin-top: 20px">
        <n-button type="primary" :disabled="!uploadedFile" @click="goToStep(2)">
          下一步
        </n-button>
      </n-space>
    </n-card>

    <!-- Step 2: 识别配置 -->
    <n-card v-if="currentStep === 2" title="识别配置">
      <n-space vertical>
        <n-form-item label="识别模板">
          <n-select
            v-model:value="selectedRecognizeTemplate"
            :options="templateOptions"
            placeholder="选择识别模板（可选，使用默认配置）"
            clearable
            @update:value="onRecognizeTemplateChange"
          />
        </n-form-item>

        <n-divider>识别规则配置</n-divider>

        <n-card size="small" title="分割级别">
          <n-space align="center">
            <n-input-number v-model:value="recognizeConfig.splitLevel" :min="1" :max="5" />
            <n-text depth="3">按该级别标题分割文档，每个标题生成一行</n-text>
          </n-space>
        </n-card>

        <n-card size="small" title="字段提取">
          <n-space vertical>
            <n-switch v-model:value="recognizeConfig.fieldExtraction.enabled">
              <template #checked>启用</template>
              <template #unchecked>禁用</template>
            </n-switch>
            <n-space v-if="recognizeConfig.fieldExtraction.enabled" align="center">
              <span>分割字段：</span>
              <n-input v-model:value="recognizeConfig.fieldExtraction.splitByField" placeholder="问题位置" style="width: 200px" />
              <n-text depth="3">按此字段分割内容块</n-text>
            </n-space>
          </n-space>
        </n-card>
      </n-space>

      <n-space justify="space-between" style="margin-top: 20px">
        <n-button @click="goToStep(1)">上一步</n-button>
        <n-button type="primary" :loading="recognizing" @click="startRecognize">
          开始识别
        </n-button>
      </n-space>
    </n-card>

    <!-- Step 3: 预览结果 -->
    <n-card v-if="currentStep === 3" title="识别结果预览">
      <n-spin :show="recognizing">
        <n-space vertical>
          <!-- 统计信息 -->
          <n-statistic-group>
            <n-statistic label="总段落数" :value="recognizeResult?.totalParagraphs || 0" />
            <n-statistic
              v-for="(count, level) in recognizeResult?.levelStats"
              :key="level"
              :label="`${level}级标题`"
              :value="count"
            />
          </n-statistic-group>

          <!-- 识别到的字段 -->
          <n-card size="small" title="识别到的字段">
            <n-space>
              <n-tag v-for="field in detectedFields" :key="field" type="info">
                {{ field }}
              </n-tag>
              <n-text v-if="!detectedFields.length" depth="3">未识别到字段</n-text>
            </n-space>
          </n-card>

          <!-- 层级树预览 -->
          <n-card size="small" title="层级结构">
            <n-tree
              :data="treeData"
              :default-expanded-keys="expandedKeys"
              block-line
              style="max-height: 300px; overflow: auto"
            />
          </n-card>

          <!-- 数据预览表格 -->
          <n-card size="small" title="数据预览（前5条）">
            <n-data-table
              :columns="previewColumns"
              :data="previewData"
              :bordered="false"
              size="small"
              :max-height="250"
            />
          </n-card>
        </n-space>
      </n-spin>

      <n-space justify="space-between" style="margin-top: 20px">
        <n-button @click="goToStep(2)">重新配置</n-button>
        <n-space>
          <n-button @click="resetRecognize">更换模板</n-button>
          <n-button type="primary" @click="goToStep(4)">
            确认，配置映射
          </n-button>
        </n-space>
      </n-space>
    </n-card>

    <!-- Step 4: 字段映射 -->
    <n-card v-if="currentStep === 4" title="字段映射配置">
      <n-space vertical>
        <n-alert type="info">
          配置识别字段到 Excel 列的映射关系。未映射的字段不会输出到 Excel。
        </n-alert>

        <!-- 输出模板选择 -->
        <n-form-item label="输出模板">
          <n-select
            v-model:value="selectedOutputTemplate"
            :options="templateOptions"
            placeholder="选择输出模板（可选）"
            clearable
          />
        </n-form-item>

        <!-- 字段映射组件 -->
        <FieldMappingEditor
          ref="fieldMappingRef"
          :fields="detectedFields"
          v-model="fieldMapping"
        />

        <!-- 预览输出列 -->
        <n-card size="small" title="输出列预览">
          <n-space>
            <n-tag v-for="col in outputColumns" :key="col.name" :type="col.isEmpty ? 'default' : 'success'">
              {{ col.name }}
              <template v-if="col.isEmpty">#</template>
            </n-tag>
          </n-space>
          <n-text depth="3" style="margin-top: 8px; display: block">
            绿色=有值，默认=模板字段（值置空），#=该列值为空
          </n-text>
        </n-card>
      </n-space>

      <n-space justify="space-between" style="margin-top: 20px">
        <n-button @click="goToStep(3)">上一步</n-button>
        <n-button type="primary" :loading="converting" @click="handleConvert">
          生成 Excel
        </n-button>
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { DocumentTextOutline } from '@vicons/ionicons5'
import { uploadFiles, previewDocument, convertFiles, getTemplates } from '../api'
import FieldMappingEditor from '../components/FieldMappingEditor.vue'

// 步骤控制
const currentStep = ref(1)

// Step 1: 上传
const uploadedFile = ref(null)

// Step 2: 识别配置
const templates = ref([])
const selectedRecognizeTemplate = ref(null)
const recognizing = ref(false)
const recognizeConfig = ref({
  splitLevel: 4,
  fieldExtraction: {
    enabled: true,
    splitByField: '问题位置'
  }
})

// Step 3: 识别结果
const recognizeResult = ref(null)
const recognizeRows = ref([])

// Step 4: 字段映射
const selectedOutputTemplate = ref(null)
const fieldMapping = ref({})
const fieldMappingRef = ref(null)
const converting = ref(false)

// 模板选项
const templateOptions = computed(() =>
  templates.value.map(t => ({ label: t.name, value: t.id }))
)

// 识别到的字段列表
const detectedFields = computed(() => {
  if (!recognizeRows.value.length) return []
  const fields = new Set()
  recognizeRows.value.forEach(row => {
    Object.keys(row).forEach(key => {
      if (!['level', 'text', 'index', 'matchType', 'parentPath'].includes(key)) {
        fields.add(key)
      }
    })
  })
  return Array.from(fields)
})

// 树形数据
const treeData = computed(() => {
  if (!recognizeResult.value?.hierarchyTree) return []
  const convertToTree = (nodes) => {
    return nodes.map((node, index) => ({
      key: `${node.index}-${index}`,
      label: `[L${node.level}] ${node.text}`,
      children: node.children?.length ? convertToTree(node.children) : undefined
    }))
  }
  return convertToTree(recognizeResult.value.hierarchyTree)
})

const expandedKeys = computed(() => {
  if (!recognizeResult.value?.hierarchyTree) return []
  return recognizeResult.value.hierarchyTree.slice(0, 2).map((n, i) => `${n.index}-${i}`)
})

// 预览表格列
const previewColumns = computed(() => {
  const cols = [{ title: '#', key: '_index', width: 40 }]
  detectedFields.value.forEach(field => {
    cols.push({
      title: field,
      key: field,
      ellipsis: { tooltip: true }
    })
  })
  return cols
})

// 预览表格数据
const previewData = computed(() => {
  return recognizeRows.value.slice(0, 5).map((row, i) => ({
    _index: i + 1,
    ...row
  }))
})

// 输出列预览
const outputColumns = computed(() => {
  const cols = []
  const mappingValues = Object.values(fieldMapping.value).filter(v => v)

  // 从模板获取列
  const template = templates.value.find(t => t.id === selectedOutputTemplate.value)
  const templateColumns = template?.columns?.map(c => c.name) || []

  // 模板列
  templateColumns.forEach(col => {
    const isMapped = mappingValues.includes(col)
    cols.push({
      name: col,
      isEmpty: !isMapped
    })
  })

  // 映射中有但模板中没有的列
  mappingValues.forEach(col => {
    if (!templateColumns.includes(col)) {
      cols.push({
        name: col,
        isEmpty: false
      })
    }
  })

  return cols
})

// 步骤跳转
function goToStep(step) {
  currentStep.value = step
}

// 上传文件
async function handleUpload({ file }) {
  try {
    const formData = new FormData()
    formData.append('files', file.file)
    const res = await uploadFiles(formData)
    if (res.files?.length > 0) {
      uploadedFile.value = res.files[0]
    }
  } catch (err) {
    alert('上传失败: ' + (err.response?.data?.error || err.message))
  }
}

// 识别模板变化
function onRecognizeTemplateChange(id) {
  if (id) {
    const template = templates.value.find(t => t.id === id)
    if (template?.rules) {
      recognizeConfig.value = { ...template.rules }
    }
  }
}

// 开始识别
async function startRecognize() {
  if (!uploadedFile.value) {
    alert('请先上传文档')
    return
  }

  recognizing.value = true

  try {
    // 调用识别 API
    const res = await previewDocument(uploadedFile.value.path, {
      headingRules: null,
      splitLevel: recognizeConfig.value.splitLevel
    })

    if (res.success) {
      recognizeResult.value = res.data

      // 提取数据行
      await extractRows()

      goToStep(3)
    } else {
      throw new Error(res.error)
    }
  } catch (err) {
    alert('识别失败: ' + (err.response?.data?.error || err.message))
  } finally {
    recognizing.value = false
  }
}

// 提取数据行
async function extractRows() {
  // 从层级树提取行数据
  recognizeRows.value = extractRowsFromTree(recognizeResult.value.hierarchyTree)
}

// 从层级树提取行数据
function extractRowsFromTree(tree) {
  const rows = []

  function traverse(nodes, parentPath = {}) {
    nodes.forEach(node => {
      const currentPath = { ...parentPath, [node.level]: node.text }
      const row = {}

      // 解析内容中的键值对
      if (node.content) {
        const kvPattern = /([^:：\n]+)[：:]\s*([^\n]+)/g
        let match
        while ((match = kvPattern.exec(node.content)) !== null) {
          const key = match[1].trim()
          const value = match[2].trim()
          row[key] = value
        }
      }

      // 只有叶子节点或指定级别才添加行
      if (!node.children?.length || node.level >= recognizeConfig.value.splitLevel) {
        rows.push(row)
      }

      if (node.children?.length) {
        traverse(node.children, currentPath)
      }
    })
  }

  traverse(tree)
  return rows
}

// 重置识别
function resetRecognize() {
  selectedRecognizeTemplate.value = null
  recognizeResult.value = null
  recognizeRows.value = []
  goToStep(2)
}

// 生成 Excel
async function handleConvert() {
  converting.value = true

  try {
    // 构建映射配置
    const fieldMappings = Object.entries(fieldMapping.value)
      .filter(([_, target]) => target)
      .map(([sourceField, targetColumn]) => ({ sourceField, targetColumn }))

    const mappingConfig = {
      splitLevel: recognizeConfig.value.splitLevel,
      fieldExtraction: recognizeConfig.value.fieldExtraction,
      fieldMappings
    }

    const res = await convertFiles({
      files: [uploadedFile.value],
      mappingConfig,
      template_id: selectedOutputTemplate.value
    })

    if (res.output_files?.length > 0) {
      const outputFile = res.output_files[0]
      window.open(`/api/download/${outputFile.output_name}`, '_blank')
      alert('转换成功！文件已开始下载')
    }
  } catch (err) {
    alert('转换失败: ' + (err.response?.data?.error || err.message))
  } finally {
    converting.value = false
  }
}

// 加载模板
async function loadTemplates() {
  try {
    templates.value = await getTemplates()
  } catch (err) {
    console.error('加载模板失败', err)
  }
}

onMounted(() => {
  loadTemplates()
})
</script>

<style scoped>
.preview-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}
</style>
