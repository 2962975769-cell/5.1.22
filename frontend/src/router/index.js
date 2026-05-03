import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/Login.vue'),
    meta: { title: '登录', requiresAuth: false }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/login/Register.vue'),
    meta: { title: '注册', requiresAuth: false }
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/Dashboard.vue'),
        meta: { title: '工作台' }
      },
      {
        path: 'vehicles',
        name: 'Vehicles',
        component: () => import('@/views/vehicles/VehicleList.vue'),
        meta: { title: '车辆管理' }
      },
      {
        path: 'vehicles/add',
        name: 'VehicleAdd',
        component: () => import('@/views/vehicles/VehicleForm.vue'),
        meta: { title: '添加车辆' }
      },
      {
        path: 'vehicles/:id',
        name: 'VehicleDetail',
        component: () => import('@/views/vehicles/VehicleDetail.vue'),
        meta: { title: '车辆详情' }
      },
      {
        path: 'sensor-monitor',
        name: 'SensorMonitor',
        component: () => import('@/views/sensors/SensorMonitor.vue'),
        meta: { title: '传感器监测' }
      },
      {
        path: 'ai-analysis',
        name: 'AIAnalysis',
        component: () => import('@/views/ai/AIAnalysis.vue'),
        meta: { title: 'AI分析' }
      },
      {
        path: 'safety-score',
        name: 'SafetyScore',
        component: () => import('@/views/ai/SafetyScore.vue'),
        meta: { title: '安全评分' }
      },
      {
        path: 'service-matching',
        name: 'ServiceMatching',
        component: () => import('@/views/services/ServiceMatching.vue'),
        meta: { title: '服务匹配' }
      },
      {
        path: 'service-orders',
        name: 'ServiceOrders',
        component: () => import('@/views/services/ServiceOrders.vue'),
        meta: { title: '服务订单' }
      },
      {
        path: 'emergency',
        name: 'Emergency',
        component: () => import('@/views/emergency/Emergency.vue'),
        meta: { title: '紧急求助' }
      },
      {
        path: 'emergency-contacts',
        name: 'EmergencyContacts',
        component: () => import('@/views/emergency/Contacts.vue'),
        meta: { title: '紧急联系人' }
      },
      {
        path: 'community',
        name: 'Community',
        component: () => import('@/views/community/Community.vue'),
        meta: { title: '车主社区' }
      },
      {
        path: 'events',
        name: 'Events',
        component: () => import('@/views/community/Events.vue'),
        meta: { title: '活动预约' }
      },
      {
        path: 'events/:id',
        name: 'EventDetail',
        component: () => import('@/views/community/EventDetail.vue'),
        meta: { title: '活动详情' }
      },
      {
        path: 'posts',
        name: 'Posts',
        component: () => import('@/views/community/Posts.vue'),
        meta: { title: '社区帖子' }
      },
      {
        path: 'posts/:id',
        name: 'PostDetail',
        component: () => import('@/views/community/PostDetail.vue'),
        meta: { title: '帖子详情' }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/user/Profile.vue'),
        meta: { title: '个人中心' }
      },
      {
        path: 'credit-score',
        name: 'CreditScore',
        component: () => import('@/views/user/CreditScore.vue'),
        meta: { title: '信用分' }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/user/Settings.vue'),
        meta: { title: '设置' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/error/NotFound.vue'),
    meta: { title: '页面不存在' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  document.title = to.meta.title ? `${to.meta.title} - 智能汽车共享平台` : '智能汽车共享与健康管理平台'
  
  if (to.meta.requiresAuth === false) {
    next()
  } else if (!userStore.isLoggedIn) {
    next('/login')
  } else {
    next()
  }
})

export default router
