<template>
  <el-container class="main-container">
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="logo">
        <el-icon v-if="isCollapse" :size="32"><Car /></el-icon>
        <template v-else>
          <el-icon :size="28"><Car /></el-icon>
          <span class="logo-text">智能汽车平台</span>
        </template>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
        class="sidebar-menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <template #title>工作台</template>
        </el-menu-item>
        
        <el-sub-menu index="vehicle">
          <template #title>
            <el-icon><Van /></el-icon>
            <span>车辆管理</span>
          </template>
          <el-menu-item index="/vehicles">车辆列表</el-menu-item>
          <el-menu-item index="/vehicles/add">添加车辆</el-menu-item>
          <el-menu-item index="/sensor-monitor">传感器监测</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="ai">
          <template #title>
            <el-icon><Cpu /></el-icon>
            <span>AI分析</span>
          </template>
          <el-menu-item index="/ai-analysis">智能分析</el-menu-item>
          <el-menu-item index="/safety-score">安全评分</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="service">
          <template #title>
            <el-icon><Service /></el-icon>
            <span>服务匹配</span>
          </template>
          <el-menu-item index="/service-matching">服务匹配</el-menu-item>
          <el-menu-item index="/service-orders">我的订单</el-menu-item>
        </el-sub-menu>
        
        <el-menu-item index="/emergency">
          <el-icon><Warning /></el-icon>
          <template #title>紧急求助</template>
        </el-menu-item>
        
        <el-menu-item index="/emergency-contacts">
          <el-icon><Phone /></el-icon>
          <template #title>紧急联系人</template>
        </el-menu-item>
        
        <el-sub-menu index="community">
          <template #title>
            <el-icon><ChatDotRound /></el-icon>
            <span>车主社区</span>
          </template>
          <el-menu-item index="/community">社区首页</el-menu-item>
          <el-menu-item index="/events">活动预约</el-menu-item>
          <el-menu-item index="/posts">社区帖子</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="toggleCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentPageTitle">{{ currentPageTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-badge :value="unreadCount" class="item">
            <el-icon class="header-icon"><Bell /></el-icon>
          </el-badge>
          
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" :src="userStore.avatar">
                <el-icon><User /></el-icon>
              </el-avatar>
              <span class="user-name">{{ userStore.realName || userStore.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="credit">信用分</el-dropdown-item>
                <el-dropdown-item command="settings">设置</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      
      <el-main class="main-content">
        <router-view />
      </el-main>
      
      <el-footer class="footer">
        <span>© 2024 智能汽车共享与健康管理平台 | Powered by Django & Vue.js</span>
      </el-footer>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isCollapse = ref(false)
const unreadCount = ref(3)

const activeMenu = computed(() => route.path)

const currentPageTitle = computed(() => route.meta.title)

const toggleCollapse = () => {
  isCollapse.value = !isCollapse.value
}

const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'credit':
      router.push('/credit-score')
      break
    case 'settings':
      router.push('/settings')
      break
    case 'logout':
      userStore.logout()
      router.push('/login')
      break
  }
}
</script>

<style lang="scss" scoped>
.main-container {
  height: 100%;
}

.sidebar {
  background-color: #304156;
  transition: width 0.3s;
  
  .logo {
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0 16px;
    background-color: #2b3a4a;
    
    .logo-text {
      margin-left: 12px;
      font-size: 18px;
      font-weight: bold;
      color: #fff;
    }
    
    .el-icon {
      color: #409EFF;
    }
  }
  
  .sidebar-menu {
    border-right: none;
    
    .el-menu-item, .el-sub-menu__title {
      height: 50px;
      line-height: 50px;
    }
  }
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  
  .header-left {
    display: flex;
    align-items: center;
    
    .collapse-btn {
      font-size: 20px;
      cursor: pointer;
      margin-right: 20px;
      transition: transform 0.3s;
      
      &:hover {
        color: #409EFF;
      }
    }
  }
  
  .header-right {
    display: flex;
    align-items: center;
    
    .item {
      margin-right: 20px;
      
      .header-icon {
        font-size: 20px;
        cursor: pointer;
      }
    }
    
    .user-info {
      display: flex;
      align-items: center;
      cursor: pointer;
      
      .user-name {
        margin: 0 8px;
        font-size: 14px;
      }
    }
  }
}

.main-content {
  background-color: #f0f2f5;
  overflow-y: auto;
}

.footer {
  background-color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
  font-size: 12px;
  box-shadow: 0 -1px 4px rgba(0, 21, 41, 0.08);
}
</style>
