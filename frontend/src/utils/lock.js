/**
 * 文档锁工具函数
 *
 * 用于管理文档锁定状态，防止多人同时编辑同一文档。
 */

import { ref, onUnmounted } from 'vue'
import { acquireLock, releaseLock, getLockStatus } from '../api'

/**
 * 使用文档锁
 * @param {string} filePath - 文件路径
 * @returns {object} { isLocked, lockedBy, tryLock, unlock, checkStatus }
 */
export function useDocumentLock(filePath) {
  const isLocked = ref(false)
  const lockedBy = ref('')
  const lockedAt = ref(null)
  const hasLock = ref(false) // 当前用户是否持有锁

  /**
   * 尝试获取锁
   * @returns {Promise<boolean>} 是否成功获取锁
   */
  async function tryLock() {
    try {
      const result = await acquireLock(filePath.value || filePath)

      if (result.success) {
        hasLock.value = true
        isLocked.value = false
        return true
      } else {
        hasLock.value = false
        isLocked.value = true
        lockedBy.value = result.locked_by
        lockedAt.value = result.locked_at
        return false
      }
    } catch (err) {
      console.error('获取锁失败:', err)
      return false
    }
  }

  /**
   * 释放锁
   */
  async function unlock() {
    try {
      await releaseLock(filePath.value || filePath)
      hasLock.value = false
      isLocked.value = false
      lockedBy.value = ''
    } catch (err) {
      console.error('释放锁失败:', err)
    }
  }

  /**
   * 检查锁状态
   */
  async function checkStatus() {
    try {
      const result = await getLockStatus(filePath.value || filePath)

      isLocked.value = result.locked
      if (result.locked) {
        lockedBy.value = result.locked_by
        lockedAt.value = result.locked_at
      } else {
        lockedBy.value = ''
        lockedAt.value = null
      }

      return result
    } catch (err) {
      console.error('检查锁状态失败:', err)
      return { locked: false }
    }
  }

  // 组件卸载时自动释放锁
  onUnmounted(() => {
    if (hasLock.value) {
      unlock()
    }
  })

  return {
    isLocked,
    lockedBy,
    lockedAt,
    hasLock,
    tryLock,
    unlock,
    checkStatus
  }
}

/**
 * 格式化锁定信息
 * @param {string} lockedBy - 锁定者 IP
 * @param {string} lockedAt - 锁定时间
 * @returns {string} 格式化后的信息
 */
export function formatLockInfo(lockedBy, lockedAt) {
  if (!lockedBy) return ''

  let info = `IP: ${lockedBy}`

  if (lockedAt) {
    const date = new Date(lockedAt)
    const now = new Date()
    const diff = Math.floor((now - date) / 1000 / 60) // 分钟

    if (diff < 1) {
      info += ' (刚刚)'
    } else if (diff < 60) {
      info += ` (${diff}分钟前)`
    } else {
      info += ` (${date.toLocaleString()})`
    }
  }

  return info
}
