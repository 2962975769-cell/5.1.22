<template>
  <div class="not-found-container">
    <div class="error-content">
      <div class="error-code">404</div>
      <h2 class="error-title">页面不存在</h2>
      <p class="error-desc">抱歉，您访问的页面不存在或已被移除</p>
      <div class="error-actions">
        <el-button type="primary" @click="goBack">
          <el-icon><ArrowLeft /></el-icon> 返回上一页
        </el-button>
        <el-button @click="goHome">
          <el-icon><House /></el-icon> 返回首页
        </el-button>
      </div>
    </div>
    <div class="error-illustration">
      <svg width="400" height="300" viewBox="0 0 400 300" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="200" cy="120" r="80" fill="#F0F2F5"/>
        <path d="M160 100L170 110L180 100" stroke="#909399" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M220 100L230 110L240 100" stroke="#909399" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M160 150Q200 130 240 150" stroke="#909399" stroke-width="4" stroke-linecap="round"/>
        <rect x="50" y="200" width="300" height="80" rx="8" fill="#F0F2F5"/>
        <rect x="70" y="220" width="80" height="40" rx="4" fill="#DCDFE6"/>
        <rect x="170" y="220" width="80" height="40" rx="4" fill="#DCDFE6"/>
        <rect x="270" y="220" width="60" height="40" rx="4" fill="#409EFF"/>
      </svg>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const goBack = () => {
  router.go(-1)
}

const goHome = () => {
  router.push('/dashboard')
}
</script>

<style lang="scss" scoped>
.not-found-container {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 60px;
  background-color: #f0f2f5;
  padding: 20px;
  
  @media (max-width: 960px) {
    flex-direction: column;
    text-align: center;
    gap: 30px;
  }
}

.error-content {
  max-width: 400px;
  
  .error-code {
    font-size: 120px;
    font-weight: 800;
    color: #409EFF;
    line-height: 1;
    margin-bottom: 20px;
    
    @media (max-width: 768px) {
      font-size: 80px;
    }
  }
  
  .error-title {
    font-size: 28px;
    font-weight: 600;
    color: #303133;
    margin-bottom: 15px;
  }
  
  .error-desc {
    font-size: 16px;
    color: #909399;
    margin-bottom: 30px;
    line-height: 1.6;
  }
  
  .error-actions {
    display: flex;
    gap: 15px;
    
    @media (max-width: 960px) {
      justify-content: center;
    }
  }
}

.error-illustration {
  opacity: 0.8;
  
  @media (max-width: 960px) {
    display: none;
  }
}
</style>
