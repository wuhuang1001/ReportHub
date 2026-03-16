<template>
  <n-space vertical :size="20">
    <!-- 智能识别转换入口 -->
    <n-card title="智能识别转换" size="small">
      <n-space align="center">
        <n-text>上传文档 → 识别结构 → 配置映射 → 转换</n-text>
        <n-button type="primary" @click="goToPreview">
          开始智能转换
        </n-button>
      </n-space>
    </n-card>

    <!-- 传统转换 -->
    <n-card title="快速转换">
      <n-space vertical>
        <!-- 文件上传 -->
        <n-upload
          multiple
          directory-dnd
          :max="10"
          :custom-request="handleUpload"
          :file-list="fileList"
          @update:file-list="fileList = $event"
          accept=".docx,.doc"
        >
          <n-upload-dragger>
            <div style="margin-bottom: 12px;">
              <n-icon size="48" :depth="3">
                <CloudUploadOutline />
              </n-icon>
            </div>
            <n-text style="font-size: 16px;">
              点击或拖拽文件到此区域上传
            </n-text>
            <n-p depth="3" style="margin: 8px 0 0 0;">
              支持 .docx, .doc 格式，最多上传 10 个文件
            </n-p>
          </n-upload-dragger>
        </n-upload>

        <!-- 模板选择 -->
        <n-form-item label="选择模板">
          <n-select
            v-model:value="selectedTemplate"
            :options="templateOptions"
            placeholder="选择转换模板（可选）"
            clearable
          />
        </n-form-item>

        <!-- 已上传文件列表 -->
        <div v-if="uploadedFiles.length > 0">
          <n-divider>已上传文件</n-divider>
          <n-list bordered>
            <n-list-item v-for="file in uploadedFiles" :key="file.saved_name">
              <n-thing :title="file.original_name">
                <template #avatar>
                  <n-icon><DocumentOutline /></n-icon>
                </template>
              </n-thing>
            </n-list-item>
          </n-list>
        </div>

        <!-- 转换按钮 -->
        <n-button
          type="primary"
          size="large"
          block
          :disabled="uploadedFiles.length === 0"
          :loading="converting"
          @click="handleConvert"
        >
          开始转换
        </n-button>

        <!-- 转换结果 -->
        <div v-if="result">
          <n-divider>转换结果</n-divider>
          <n-list bordered>
            <n-list-item v-for="file in result.output_files" :key="file.output_name">
              <n-thing :title="file.original_name">
                <template #action>
                  <n-button size="small" @click="downloadFile(file.output_name)">
                    下载 Excel
                  </n-button>
                </template>
              </n-thing>
            </n-list-item>
          </n-list>
        </div>
      </n-space>
    </n-card>
  </n-space>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useMessage } from 'naive-ui'
import { CloudUploadOutline, DocumentOutline } from '@vicons/ionicons5'
import { uploadFiles, convertFiles, getTemplates } from '../api'

const router = useRouter()
const message = useMessage()
const fileList = ref([])
const uploadedFiles = ref([])
const templates = ref([])
const selectedTemplate = ref(null)
const converting = ref(false)
const result = ref(null)

const templateOptions = computed(() =>
  templates.value.map(t => ({
    label: t.name,
    value: t.id
  }))
)

function goToPreview() {
  router.push('/preview')
}

async function handleUpload({ file }) {
  const formData = new FormData()
  formData.append('files', file.file)

  try {
    const res = await uploadFiles(formData)
    if (res.files) {
      uploadedFiles.value = res.files
      message.success('文件上传成功')
    }
  } catch (err) {
    message.error('上传失败: ' + (err.response?.data?.error || err.message))
  }
}

async function handleConvert() {
  if (uploadedFiles.value.length === 0) return

  converting.value = true
  try {
    // 获取选中模板的规则配置
    let mappingConfig = null
    if (selectedTemplate.value) {
      const template = templates.value.find(t => t.id === selectedTemplate.value)
      if (template?.rules) {
        mappingConfig = template.rules
      }
    }

    const res = await convertFiles({
      files: uploadedFiles.value,
      template_id: selectedTemplate.value,
      mappingConfig
    })
    result.value = res
    message.success('转换成功')
  } catch (err) {
    message.error('转换失败: ' + (err.response?.data?.error || err.message))
  } finally {
    converting.value = false
  }
}

function downloadFile(filename) {
  window.open(`/api/download/${filename}`, '_blank')
}

onMounted(async () => {
  try {
    templates.value = await getTemplates()
  } catch (err) {
    console.error('加载模板失败', err)
  }
})
</script>
