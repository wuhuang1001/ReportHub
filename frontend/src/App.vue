<template>
  <n-config-provider>
    <n-message-provider>
      <n-dialog-provider>
        <n-layout has-sider>
        <n-layout-sider
          bordered
          collapse-mode="width"
          :collapsed-width="64"
          :width="200"
          :collapsed="collapsed"
          show-trigger
          @collapse="collapsed = true"
          @expand="collapsed = false"
        >
          <n-menu
            :collapsed="collapsed"
            :collapsed-width="64"
            :collapsed-icon-size="22"
            :options="menuOptions"
            :value="currentKey"
            @update:value="handleMenuSelect"
          />
        </n-layout-sider>
        <n-layout>
          <n-layout-header bordered style="height: 60px; padding: 0 20px; display: flex; align-items: center;">
            <h2 style="margin: 0;">ReportHub</h2>
            <span style="margin-left: 10px; color: #999;">测试记录转换工具</span>
          </n-layout-header>
          <n-layout-content style="padding: 20px;">
            <router-view />
          </n-layout-content>
        </n-layout>
      </n-layout>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { ref, computed, h } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { NIcon } from 'naive-ui'
import {
  DocumentOutline,
  FolderOutline,
  TimeOutline,
  PeopleOutline
} from '@vicons/ionicons5'

const router = useRouter()
const route = useRoute()
const collapsed = ref(false)

const currentKey = computed(() => {
  if (route.path === '/' || route.path === '/preview') return 'preview'
  if (route.path === '/templates') return 'templates'
  if (route.path === '/history') return 'history'
  if (route.path === '/shared') return 'shared'
  return 'preview'
})

function renderIcon(icon) {
  return () => h(NIcon, null, { default: () => h(icon) })
}

const menuOptions = [
  {
    label: '智能转换',
    key: 'preview',
    icon: renderIcon(DocumentOutline)
  },
  {
    label: '模板管理',
    key: 'templates',
    icon: renderIcon(FolderOutline)
  },
  {
    label: '历史记录',
    key: 'history',
    icon: renderIcon(TimeOutline)
  },
  {
    label: '共享文档',
    key: 'shared',
    icon: renderIcon(PeopleOutline)
  }
]

function handleMenuSelect(key) {
  const routes = {
    preview: '/preview',
    templates: '/templates',
    history: '/history',
    shared: '/shared'
  }
  router.push(routes[key])
}
</script>

<style>
body {
  margin: 0;
  padding: 0;
}
</style>
