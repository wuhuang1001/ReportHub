<template>
  <n-card title="映射配置" size="small">
    <n-space vertical>
      <!-- 字段映射 -->
      <n-card title="字段映射" size="small" :bordered="false">
        <template #header-extra>
          <n-button size="small" @click="addFieldMapping">添加映射</n-button>
        </template>

        <n-space vertical>
          <n-space v-for="(mapping, index) in fieldMappings" :key="index" align="center">
            <n-tag type="info" size="small">L{{ mapping.level }}</n-tag>
            <span>→</span>
            <n-input
              v-model:value="mapping.targetColumn"
              placeholder="目标列名"
              size="small"
              style="width: 150px"
            />
            <n-button size="tiny" quaternary @click="removeFieldMapping(index)">
              <template #icon>
                <n-icon><CloseOutline /></n-icon>
              </template>
            </n-button>
          </n-space>
          <n-text v-if="!fieldMappings.length" depth="3">
            暂无字段映射，点击右上角添加
          </n-text>
        </n-space>
      </n-card>

      <!-- 内容映射 -->
      <n-card title="内容映射" size="small" :bordered="false">
        <n-space align="center">
          <span>内容写入列：</span>
          <n-input
            v-model:value="contentTargetColumn"
            placeholder="问题描述"
            size="small"
            style="width: 150px"
          />
        </n-space>
      </n-card>

      <!-- 字段提取 -->
      <n-card title="字段提取" size="small" :bordered="false">
        <n-space vertical>
          <n-switch v-model:value="fieldExtractionEnabled">
            <template #checked>启用</template>
            <template #unchecked>禁用</template>
          </n-switch>
          <n-space v-if="fieldExtractionEnabled" align="center">
            <span>按字段分割：</span>
            <n-input
              v-model:value="splitByField"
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

      <!-- 问题标记 -->
      <n-card title="问题标记" size="small" :bordered="false">
        <n-space vertical>
          <n-switch v-model:value="problemMarkerEnabled">
            <template #checked>启用</template>
            <template #unchecked>禁用</template>
          </n-switch>

          <n-space v-if="problemMarkerEnabled" align="center">
            <span>标记模式：</span>
            <n-input
              v-model:value="problemPatterns"
              placeholder="?, 问题"
              size="small"
              style="width: 200px"
            />
          </n-space>
        </n-space>
      </n-card>

      <!-- 分割级别 -->
      <n-card title="分割级别" size="small" :bordered="false">
        <n-space align="center">
          <span>按</span>
          <n-input-number
            v-model:value="splitLevel"
            :min="1"
            :max="5"
            size="small"
            style="width: 80px"
          />
          <span>级标题分割内容</span>
        </n-space>
      </n-card>
    </n-space>
  </n-card>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { CloseOutline } from '@vicons/ionicons5'

const props = defineProps({
  levelStats: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:config'])

// 配置状态
const fieldMappings = ref([])
const contentTargetColumn = ref('问题描述')
const problemMarkerEnabled = ref(false)
const problemPatterns = ref('?, 问题')
const splitLevel = ref(2)
const fieldExtractionEnabled = ref(false)
const splitByField = ref('问题位置')

// 级别名称映射
const levelNames = {
  1: '测试项',
  2: '测试模块',
  3: '功能点',
  4: '测试点',
  5: '详细描述'
}

// 初始化字段映射
function initFieldMappings() {
  if (props.levelStats && Object.keys(props.levelStats).length > 0) {
    const mappings = []
    for (const level of Object.keys(props.levelStats).map(Number).sort((a, b) => a - b)) {
      mappings.push({
        level,
        targetColumn: levelNames[level] || `L${level}标题`
      })
    }
    fieldMappings.value = mappings
  }
}

// 添加字段映射
function addFieldMapping() {
  const maxLevel = Math.max(0, ...fieldMappings.value.map(m => m.level))
  fieldMappings.value.push({
    level: maxLevel + 1,
    targetColumn: ''
  })
}

// 移除字段映射
function removeFieldMapping(index) {
  fieldMappings.value.splice(index, 1)
}

// 导出配置
function getConfig() {
  return {
    fieldMappings: [...fieldMappings.value],
    contentMapping: {
      targetColumn: contentTargetColumn.value,
      format: 'append'
    },
    problemMarker: {
      enabled: problemMarkerEnabled.value,
      patterns: problemPatterns.value.split(',').map(s => s.trim()).filter(Boolean),
      targetColumn: '状态',
      markedValue: '有问题'
    },
    fieldExtraction: {
      enabled: fieldExtractionEnabled.value,
      splitByField: splitByField.value,
      patterns: []
    },
    splitLevel: splitLevel.value
  }
}

// 监听 levelStats 变化
watch(() => props.levelStats, () => {
  initFieldMappings()
}, { immediate: true })

// 监听配置变化，通知父组件
watch([fieldMappings, contentTargetColumn, problemMarkerEnabled, problemPatterns, splitLevel, fieldExtractionEnabled, splitByField], () => {
  emit('update:config', getConfig())
}, { deep: true })

// 暴露方法给父组件
defineExpose({ getConfig })

onMounted(() => {
  initFieldMappings()
})
</script>
