import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login, register, getUserInfo } from '@/api/user'

export const useUserStore = defineStore('user', () => {
  const token = ref('')
  const userInfo = ref(null)
  
  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => userInfo.value?.username || '')
  const realName = computed(() => userInfo.value?.real_name || '')
  const userType = computed(() => userInfo.value?.user_type || 'owner')
  const creditScore = computed(() => userInfo.value?.credit_score || 100)
  const avatar = computed(() => userInfo.value?.avatar || '')

  async function handleLogin(loginData) {
    try {
      const res = await login(loginData)
      token.value = res.data.access
      await fetchUserInfo()
      return { success: true }
    } catch (error) {
      return { success: false, message: error.message || '登录失败' }
    }
  }

  async function handleRegister(registerData) {
    try {
      const res = await register(registerData)
      return { success: true, message: '注册成功' }
    } catch (error) {
      return { success: false, message: error.message || '注册失败' }
    }
  }

  async function fetchUserInfo() {
    try {
      const res = await getUserInfo()
      userInfo.value = res.data
    } catch (error) {
      console.error('获取用户信息失败:', error)
    }
  }

  function updateToken(newToken) {
    token.value = newToken
  }

  function updateUserInfo(info) {
    userInfo.value = { ...userInfo.value, ...info }
  }

  function logout() {
    token.value = ''
    userInfo.value = null
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    username,
    realName,
    userType,
    creditScore,
    avatar,
    handleLogin,
    handleRegister,
    fetchUserInfo,
    updateToken,
    updateUserInfo,
    logout
  }
}, {
  persist: {
    key: 'smart-car-user',
    storage: localStorage,
    paths: ['token', 'userInfo']
  }
})
