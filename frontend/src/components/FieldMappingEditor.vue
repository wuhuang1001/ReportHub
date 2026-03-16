<template>
  <n-card title="字段映射" size="small">
    <n-space vertical>
      <n-alert v-if="!fields.length" type="info">
        暂无识别到的字段
      </n-alert>

      <n-data-table
        v-else
        :columns="columns"
        :data="tableData"
        :bordered="false"
        size="small"
      />
    </n-space>
  </n-card>
</template>

<script setup>
import { ref, computed, watch, h } from 'vue'
import { NInput } from 'naive-ui'

const props = defineProps({
  fields: {
    type: Array,
    default: () => []
  },
  modelValue: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue'])

// 内部映射数据
const mapping = ref({ ...props.modelValue })

// 表格列定义
const columns = [
  {
    title: '识别字段',
    key: 'field',
    width: 150,
    render: (row) => h('span', { style: 'font-weight: 500' }, row.field)
  },
  {
    title: 'Excel 列名',
    key: 'target',
    render: (row) => h(NInput, {
      value: mapping.value[row.field] || '',
      onUpdateValue: (val) => {
        mapping.value[row.field] = val
        emit('update:modelValue', { ...mapping.value })
      },
      placeholder: '输入 Excel 列名',
      size: 'small'
    })
  }
]

// 表格数据
const tableData = computed(() => {
  return props.fields.map(field => ({
    field,
    target: mapping.value[field] || ''
  }))
})

// 监听外部值变化
watch(() => props.modelValue, (val) => {
  mapping.value = { ...val }
}, { deep: true })

// 监听字段变化，自动初始化映射
watch(() => props.fields, (fields) => {
  fields.forEach(field => {
    if (!mapping.value[field]) {
      mapping.value[field] = field // 默认映射为相同名称
    }
  })
  emit('update:modelValue', { ...mapping.value })
}, { immediate: true })

// 暴露方法
defineExpose({
  getMapping: () => ({ ...mapping.value }),
  setMapping: (val) => {
    mapping.value = { ...val }
  }
})
</script>
