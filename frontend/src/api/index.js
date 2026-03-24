import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000
})

// 响应拦截器
api.interceptors.response.use(
  response => response.data,
  error => Promise.reject(error)
)

// 模板 API
export async function getTemplates() {
  return api.get('/templates')
}

export async function getTemplate(id) {
  return api.get(`/templates/${id}`)
}

export async function createTemplate(data) {
  return api.post('/templates', data)
}

export async function updateTemplate(id, data) {
  return api.put(`/templates/${id}`, data)
}

export async function deleteTemplate(id) {
  return api.delete(`/templates/${id}`)
}

// 文件上传转换 API
export async function uploadFiles(formData) {
  return axios.post('/api/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000
  }).then(res => res.data)
}

export async function convertFiles(data) {
  return api.post('/convert', data)
}

// 下载文件（支持打包）
export function getDownloadUrl(filename, pack = false) {
  const base = `/api/download/${filename}`
  return pack ? `${base}?pack=true` : base
}

// 历史记录 API
export async function getHistory() {
  return api.get('/history')
}

export async function getHistoryDetail(id) {
  return api.get(`/history/${id}`)
}

// 模板导入导出 API
export async function exportTemplates(ids) {
  return api.post('/templates/export', { ids }, {
    responseType: 'blob'
  })
}

export async function importTemplates(formData) {
  return axios.post('/api/templates/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }).then(res => res.data)
}

// 文档预览 API
export async function previewDocument(filePath, rules) {
  return api.post('/preview', { filePath, rules })
}

export async function getDefaultRules() {
  return api.get('/preview/default-rules')
}

// 文档锁 API
export async function acquireLock(filePath) {
  return api.post('/lock', { filePath })
}

export async function releaseLock(filePath) {
  return api.post('/unlock', { filePath })
}

export async function getLockStatus(filePath) {
  return api.get('/lock/status', { params: { filePath } })
}

// 规则生成 API
export async function generateRules(samples) {
  return api.post('/generate-rules', { samples })
}

export async function testRules(rules, samples) {
  return api.post('/test-rules', { rules, samples })
}

// 共享文档 API
export async function listSharedDocuments() {
  return api.get('/shared')
}

export async function getSharedDocument(id) {
  return api.get(`/shared/${id}`)
}

export async function saveSharedDocument(id, data) {
  return api.put(`/shared/${id}`, data)
}

export async function releaseDocumentLock(id) {
  return api.post(`/shared/${id}/release`)
}

export async function deleteSharedDocument(id) {
  return api.delete(`/shared/${id}`)
}

export async function importToShared(filename, name) {
  return api.post('/shared/import', { filename, name })
}

export async function addRowToDocument(id, row) {
  return api.post(`/shared/${id}/add-row`, { row })
}

export async function deleteRowFromDocument(id, rowIndex) {
  return api.post(`/shared/${id}/delete-row`, { rowIndex })
}

export function getSharedExportUrl(id) {
  return `/api/shared/${id}/export`
}
