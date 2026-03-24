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
      <n-alert type="info" style="margin-bottom: 16px">
        <template #header>操作说明</template>
        请上传需要转换的 Word 测试记录文档（.docx 或 .doc 格式）。系统将自动识别文档结构并提取数据。
      </n-alert>

      <n-alert type="info" style="margin-bottom: 16px">
        <template #header>测试文档</template>
        <n-space align="center">
          <n-text>下载测试文档进行功能验证：</n-text>
          <n-button text type="primary" tag="a" href="/static/ceshi_test.docx" download>
            ceshi_test.docx
          </n-button>
        </n-space>
      </n-alert>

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
      <n-alert type="info" style="margin-bottom: 16px">
        <template #header>配置说明</template>
        <n-ul>
          <n-li><strong>分割级别</strong>：按该级别的标题分割文档，每个标题生成一行数据</n-li>
          <n-li><strong>字段提取</strong>：从内容中自动提取"字段名：值"格式的数据</n-li>
        </n-ul>
      </n-alert>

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

        <n-card size="small" title="标题级别配置">
          <n-space vertical>
            <n-space align="center">
              <span>配置项名称：</span>
              <n-select
                v-model:value="recognizeConfig.titleLevelConfig.configItemLevel"
                :options="[{label: 'L1 标题', value: 1}, {label: 'L2 标题', value: 2}, {label: 'L3 标题', value: 3}, {label: 'L4 标题', value: 4}, {label: 'L5 标题', value: 5}]"
                style="width: 100px"
              />
              <n-text depth="3">对应 Excel 中的"配置项名称"列</n-text>
            </n-space>
            <n-space align="center">
              <span>漏洞名称：</span>
              <n-select
                v-model:value="recognizeConfig.titleLevelConfig.vulnerabilityLevel"
                :options="[{label: 'L1 标题', value: 1}, {label: 'L2 标题', value: 2}, {label: 'L3 标题', value: 3}, {label: 'L4 标题', value: 4}, {label: 'L5 标题', value: 5}]"
                style="width: 100px"
              />
              <n-text depth="3">对应 Excel 中的"漏洞名称"列</n-text>
            </n-space>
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

        <n-card size="small" title="问题筛选">
          <n-space vertical>
            <n-switch v-model:value="recognizeConfig.problemFilter.enabled">
              <template #checked>启用</template>
              <template #unchecked>禁用</template>
            </n-switch>
            <n-space v-if="recognizeConfig.problemFilter.enabled" align="center">
              <n-input v-model:value="recognizeConfig.problemFilter.pattern" placeholder="-问题" style="width: 120px" />
              <n-select v-model:value="recognizeConfig.problemFilter.mode"
                :options="[{label: '只保留匹配项', value: 'include'}, {label: '排除匹配项', value: 'exclude'}]"
                style="width: 140px" />
              <n-text depth="3">标题包含关键词的项</n-text>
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
            <n-space vertical>
              <n-space>
                <n-tag v-for="field in detectedFields" :key="field"
                  :type="disabledPreviewFields.includes(field) ? 'default' : 'info'"
                  :style="disabledPreviewFields.includes(field) ? 'text-decoration: line-through' : ''"
                >
                  <n-switch size="small"
                    :value="!disabledPreviewFields.includes(field)"
                    @update:value="(val) => togglePreviewField(field, val)"
                    style="margin-right: 4px"
                  />
                  <span>{{ field }}</span>
                </n-tag>
                <n-text v-if="!detectedFields.length" depth="3">未识别到字段</n-text>
              </n-space>
            </n-space>
          </n-card>

          <!-- 层级树预览 -->
          <n-card size="small" title="层级结构">
            <template #header-extra>
              <n-space>
                <n-tag v-if="rangeStart !== null" type="success" closable @close="rangeStart = null">
                  起点: {{ getHeadingByText(rangeStart)?.text || `索引 ${rangeStart}` }}
                </n-tag>
                <n-tag v-if="rangeEnd !== null" type="warning" closable @close="rangeEnd = null">
                  终点: {{ getHeadingByText(rangeEnd)?.text || `索引 ${rangeEnd}` }}
                </n-tag>
              </n-space>
            </template>
            <n-alert v-if="rangeStart !== null || rangeEnd !== null" type="info" style="margin-bottom: 12px">
              已选择转换范围，只处理选定区域内的内容
            </n-alert>
            <n-tree
              :data="treeDataWithActions"
              :default-expanded-keys="expandedKeys"
              block-line
              style="max-height: 300px; overflow: auto"
            />
          </n-card>

          <!-- 范围选择 -->
          <n-card size="small" title="范围选择（可选）">
            <n-text depth="3" style="margin-bottom: 8px; display: block">
              选择转换范围，只处理选定区域内的内容
            </n-text>
            <n-space vertical>
              <n-button-group size="small">
                <n-button @click="rangeStart = null; rangeEnd = null">
                  清除范围
                </n-button>
              </n-button-group>
              <n-scrollbar style="max-height: 200px">
                <n-list bordered size="small">
                  <n-list-item v-for="heading in allHeadings" :key="heading.index">
                    <template #prefix>
                      <n-tag size="small" :type="heading.level === 1 ? 'primary' : 'default'">
                        L{{ heading.level }}
                      </n-tag>
                    </template>
                    <n-ellipsis style="max-width: 300px">{{ heading.text }}</n-ellipsis>
                    <template #suffix>
                      <n-button-group size="tiny">
                        <n-button
                          size="tiny"
                          :type="rangeStart === heading.index ? 'success' : 'default'"
                          @click="setRangeStart(heading.index)"
                        >
                          起点
                        </n-button>
                        <n-button
                          size="tiny"
                          :type="rangeEnd === heading.index ? 'warning' : 'default'"
                          @click="setRangeEnd(heading.index)"
                        >
                          终点
                        </n-button>
                      </n-button-group>
                    </template>
                  </n-list-item>
                </n-list>
              </n-scrollbar>
            </n-space>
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

          <!-- 规则标记区域 -->
          <n-card size="small" title="规则标记（可选）">
            <n-alert type="info" style="margin-bottom: 12px">
              通过标记示例内容生成自定义规则。点击下方按钮添加标记样本。
            </n-alert>

            <!-- 已标记的样本列表 -->
            <n-list v-if="markedSamples.length > 0" bordered size="small" style="margin-bottom: 12px">
              <n-list-item v-for="(sample, idx) in markedSamples" :key="idx">
                <template #prefix>
                  <n-tag :type="sample.type === 'heading' ? 'success' : 'info'" size="small">
                    {{ sample.type === 'heading' ? `标题L${sample.level}` : '字段' }}
                  </n-tag>
                </template>
                <n-ellipsis style="max-width: 400px">{{ sample.text }}</n-ellipsis>
                <template #suffix>
                  <n-button size="tiny" @click="removeSample(idx)">删除</n-button>
                </template>
              </n-list-item>
            </n-list>

            <!-- 添加标记表单 -->
            <n-space vertical>
              <n-input
                v-model:value="newSampleText"
                type="textarea"
                placeholder="输入示例文本，如：1.1 登录模块 或 问题位置：登录页面"
                :rows="2"
              />
              <n-space>
                <n-select
                  v-model:value="newSampleType"
                  :options="sampleTypeOptions"
                  style="width: 120px"
                />
                <n-input-number
                  v-if="newSampleType === 'heading'"
                  v-model:value="newSampleLevel"
                  :min="1"
                  :max="5"
                  style="width: 80px"
                />
                <n-input
                  v-if="newSampleType === 'field'"
                  v-model:value="newSampleFieldName"
                  placeholder="字段名"
                  style="width: 120px"
                />
                <n-button type="primary" @click="addSample" :disabled="!newSampleText">
                  添加标记
                </n-button>
              </n-space>
            </n-space>

            <!-- 生成规则按钮 -->
            <n-space style="margin-top: 12px">
              <n-button @click="generateRulesFromSamples" :loading="generatingRules" :disabled="markedSamples.length < 2">
                生成规则
              </n-button>
              <n-button v-if="generatedRules" @click="saveRulesToTemplate">
                保存到模板
              </n-button>
            </n-space>

            <!-- 生成的规则预览 -->
            <n-collapse v-if="generatedRules" style="margin-top: 12px">
              <n-collapse-item title="生成的规则预览" name="rules">
                <n-code :code="JSON.stringify(generatedRules, null, 2)" language="json" />
              </n-collapse-item>
            </n-collapse>
          </n-card>
        </n-space>
      </n-spin>

      <n-space justify="space-between" style="margin-top: 20px">
        <n-button @click="goToStep(2)">重新配置</n-button>
        <n-space>
          <n-button @click="resetRecognize">更换模板</n-button>
          <n-button type="primary" :disabled="!recognizeResult?.hierarchyTree?.length" @click="goToStep(4)">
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
          v-model:disabledFields="disabledFields"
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
        <n-button type="primary" :loading="converting" :disabled="!hasFieldMapping" @click="handleConvert">
          生成 Excel
        </n-button>
      </n-space>
    </n-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, h } from 'vue'
import { DocumentTextOutline } from '@vicons/ionicons5'
import { NButton, NButtonGroup, NSpace, NSwitch, useMessage, useDialog } from 'naive-ui'
import { uploadFiles, previewDocument, convertFiles, getTemplates, getDownloadUrl, generateRules as apiGenerateRules, createTemplate } from '../api'
import FieldMappingEditor from '../components/FieldMappingEditor.vue'

const message = useMessage()
const dialog = useDialog()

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
  // 标题级别配置：哪级标题对应配置项名称和漏洞名称
  titleLevelConfig: {
    configItemLevel: 3,      // 配置项名称对应的标题级别
    vulnerabilityLevel: 4    // 漏洞名称对应的标题级别
  },
  fieldExtraction: {
    enabled: false,          // 默认禁用分割
    splitByField: '问题位置'
  },
  problemFilter: {
    enabled: true,
    pattern: '-问题',
    mode: 'include'
  }
})

// Step 3: 识别结果
const recognizeResult = ref(null)
const recognizeRows = ref([])
const rangeStart = ref(null)
const rangeEnd = ref(null)

// Step 4: 字段映射
const selectedOutputTemplate = ref(null)
const fieldMapping = ref({})
const fieldMappingRef = ref(null)
const converting = ref(false)
const disabledFields = ref([])

// 规则标记
const markedSamples = ref([])
const newSampleText = ref('')
const newSampleType = ref('heading')
const newSampleLevel = ref(1)
const newSampleFieldName = ref('')
const generatedRules = ref(null)
const generatingRules = ref(false)

// 样本类型选项
const sampleTypeOptions = [
  { label: '标题', value: 'heading' },
  { label: '字段', value: 'field' }
]

// 模板选项
const templateOptions = computed(() =>
  templates.value.map(t => ({ label: t.name, value: t.id }))
)

// 识别到的字段列表 - 直接使用后端返回的结果
const detectedFields = computed(() => {
  return recognizeResult.value?.detectedFields || []
})

// Step 3 预览中禁用的字段
const disabledPreviewFields = ref([])

// 切换字段启用状态
function togglePreviewField(field, enabled) {
  if (enabled) {
    disabledPreviewFields.value = disabledPreviewFields.value.filter(f => f !== field)
  } else {
    disabledPreviewFields.value.push(field)
  }
  // 同步到 Step 4 的禁用字段
  disabledFields.value = [...disabledPreviewFields.value]
}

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

// 带操作按钮的树形数据
const treeDataWithActions = computed(() => {
  if (!recognizeResult.value?.hierarchyTree) return []
  const convertToTree = (nodes) => {
    return nodes.map((node, index) => ({
      key: `${node.index}-${index}`,
      label: `[L${node.level}] ${node.text}`,
      index: node.index,
      children: node.children?.length ? convertToTree(node.children) : undefined
    }))
  }
  return convertToTree(recognizeResult.value.hierarchyTree)
})

// 设置范围起点
function setRangeStart(index) {
  rangeStart.value = index
  // 如果终点小于起点，清除终点
  if (rangeEnd.value !== null && rangeEnd.value <= index) {
    rangeEnd.value = null
  }
}

// 设置范围终点
function setRangeEnd(index) {
  rangeEnd.value = index
  // 如果起点大于终点，清除起点
  if (rangeStart.value !== null && rangeStart.value >= index) {
    rangeStart.value = null
  }
}

// 根据索引获取标题
function getHeadingByText(index) {
  return allHeadings.value.find(h => h.index === index)
}

// 获取所有标题的扁平列表
const allHeadings = computed(() => {
  if (!recognizeResult.value?.hierarchyTree) return []
  const headings = []
  function collect(nodes) {
    nodes.forEach((node, index) => {
      headings.push({ index: node.index, text: node.text, level: node.level })
      if (node.children?.length) {
        collect(node.children)
      }
    })
  }
  collect(recognizeResult.value.hierarchyTree)
  return headings.sort((a, b) => a.index - b.index)
})

// 预览表格列
const previewColumns = computed(() => {
  const cols = [{ title: '#', key: '_index', width: 40 }]
  // 只显示未禁用的字段
  detectedFields.value
    .filter(field => !disabledPreviewFields.value.includes(field))
    .forEach(field => {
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

// 是否有有效的字段映射
const hasFieldMapping = computed(() => {
  return Object.values(fieldMapping.value).some(v => v)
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
    message.error('上传失败: ' + (err.response?.data?.error || err.message))
  }
}

// 识别模板变化
function onRecognizeTemplateChange(id) {
  if (id) {
    const template = templates.value.find(t => t.id === id)
    if (template?.rules) {
      // 合并默认值，确保 fieldExtraction 不为空
      recognizeConfig.value = {
        splitLevel: template.rules.splitLevel ?? 4,
        fieldExtraction: template.rules.fieldExtraction ?? { enabled: true, splitByField: '问题位置' }
      }
    }
  }
}

// 开始识别
async function startRecognize() {
  if (!uploadedFile.value) {
    message.warning('请先上传文档')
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
    message.error('识别失败: ' + (err.response?.data?.error || err.message))
  } finally {
    recognizing.value = false
  }
}

// 提取数据行
async function extractRows() {
  // 从层级树提取行数据
  recognizeRows.value = extractRowsFromTree(recognizeResult.value.hierarchyTree)
}

// 从层级树提取行数据 - 使用后端返回的 extractedFields
function extractRowsFromTree(tree) {
  const rows = []

  function traverse(nodes, parentPath = {}) {
    nodes.forEach(node => {
      const currentPath = { ...parentPath, [node.level]: node.text }

      // 使用后端返回的提取字段
      const row = node.extractedFields || {}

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
  rangeStart.value = null
  rangeEnd.value = null
  markedSamples.value = []
  generatedRules.value = null
  goToStep(2)
}

// 添加标记样本
function addSample() {
  if (!newSampleText.value) return

  const sample = {
    text: newSampleText.value,
    type: newSampleType.value
  }

  if (newSampleType.value === 'heading') {
    sample.level = newSampleLevel.value
  } else if (newSampleType.value === 'field') {
    sample.fieldName = newSampleFieldName.value || '未知字段'
  }

  markedSamples.value.push(sample)

  // 重置输入
  newSampleText.value = ''
}

// 删除标记样本
function removeSample(idx) {
  markedSamples.value.splice(idx, 1)
}

// 生成规则
async function generateRulesFromSamples() {
  if (markedSamples.value.length < 2) {
    message.warning('至少需要 2 个标记样本才能生成规则')
    return
  }

  generatingRules.value = true
  try {
    const res = await apiGenerateRules(markedSamples.value)
    if (res.success) {
      generatedRules.value = res.rules
      message.success('规则生成成功！')
    } else {
      throw new Error(res.error)
    }
  } catch (err) {
    message.error('生成规则失败: ' + (err.response?.data?.error || err.message))
  } finally {
    generatingRules.value = false
  }
}

// 模板名称输入
const saveTemplateName = ref('')

// 保存规则到模板
async function saveRulesToTemplate() {
  if (!generatedRules.value) return

  saveTemplateName.value = ''

  dialog.create({
    title: '保存模板',
    content: () => h('div', [
      h('p', { style: 'margin-bottom: 8px' }, '请输入模板名称：'),
      h('input', {
        type: 'text',
        class: 'n-input__input-el',
        style: 'width: 100%; padding: 8px 12px; border: 1px solid #e0e0e6; border-radius: 3px; outline: none;',
        placeholder: '模板名称',
        onInput: (e) => { saveTemplateName.value = e.target.value }
      })
    ]),
    positiveText: '保存',
    negativeText: '取消',
    onPositiveClick: async () => {
      if (!saveTemplateName.value.trim()) {
        message.warning('模板名称不能为空')
        return false
      }
      try {
        await createTemplate({
          name: saveTemplateName.value.trim(),
          description: '通过规则标记生成',
          columns: [],
          rules: generatedRules.value
        })
        message.success('模板保存成功！')
        await loadTemplates()
      } catch (err) {
        message.error('保存模板失败: ' + (err.response?.data?.error || err.message))
        return false
      }
    }
  })
}

// 生成 Excel
async function handleConvert() {
  converting.value = true

  try {
    // 构建映射配置
    const fieldMappings = Object.entries(fieldMapping.value)
      .filter(([source, target]) => target && !disabledFields.value.includes(source))
      .map(([sourceField, targetColumn]) => ({ sourceField, targetColumn }))

    const mappingConfig = {
      splitLevel: recognizeConfig.value.splitLevel,
      titleLevelConfig: recognizeConfig.value.titleLevelConfig,
      fieldExtraction: recognizeConfig.value.fieldExtraction,
      problemFilter: recognizeConfig.value.problemFilter,
      fieldMappings
    }

    const res = await convertFiles({
      files: [uploadedFile.value],
      mappingConfig,
      template_id: selectedOutputTemplate.value,
      rangeStart: rangeStart.value,
      rangeEnd: rangeEnd.value
    })

    if (res.output_files?.length > 0) {
      const outputFile = res.output_files[0]

      // 检查是否有图片
      const hasImages = outputFile.images?.length > 0
      const hasUnsupported = outputFile.unsupported_formats?.length > 0

      // 构建提示信息
      let resultMessage = '转换成功！'
      if (hasImages) {
        resultMessage += ` 提取了 ${outputFile.images.length} 张图片。`
      }
      if (hasUnsupported) {
        resultMessage += ` 警告：${outputFile.unsupported_formats.length} 张图片无法提取（格式不支持）。`
      }

      // 显示结果并下载
      dialog.success({
        title: '转换完成',
        content: resultMessage,
        positiveText: '下载文件',
        onPositiveClick: () => {
          const downloadUrl = getDownloadUrl(outputFile.output_name, hasImages)
          window.open(downloadUrl, '_blank')
        }
      })
    }
  } catch (err) {
    message.error('转换失败: ' + (err.response?.data?.error || err.message))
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
