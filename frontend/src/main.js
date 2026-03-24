import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import naive from 'naive-ui'
import App from './App.vue'
import Home from './views/Home.vue'
import Templates from './views/Templates.vue'
import History from './views/History.vue'
import Preview from './views/Preview.vue'
import Shared from './views/Shared.vue'

// 修复 Edge 浏览器闪烁和无法最小化问题
// vue-router 在 visibilitychange 事件中调用 history.replaceState 保存滚动位置
// 这在 Edge 浏览器中会导致闪烁和无法最小化
// 在捕获阶段拦截事件，阻止 vue-router 的监听器执行
document.addEventListener('visibilitychange', (e) => {
  if (document.visibilityState === 'hidden') {
    e.stopImmediatePropagation()
  }
}, true)

const routes = [
  { path: '/', component: Home },
  { path: '/templates', component: Templates },
  { path: '/history', component: History },
  { path: '/preview', component: Preview },
  { path: '/shared', component: Shared }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

const app = createApp(App)
app.use(router)
app.use(naive)
app.mount('#app')
