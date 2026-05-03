<template>
  <div class="emergency-container">
    <div class="page-header">
      <h2 class="page-title">紧急求助</h2>
    </div>
    
    <el-row :gutter="20">
      <el-col :md="16" :sm="24">
        <el-card class="sos-card">
          <div class="sos-content">
            <div 
              class="sos-button" 
              :class="{ pressed: isPressed }"
              @mousedown="onSosPress"
              @mouseup="onSosRelease"
              @touchstart="onSosPress"
              @touchend="onSosRelease"
            >
              <span class="sos-text" v-if="!isPressed">SOS</span>
              <span class="sos-text" v-else>确认</span>
              <span class="sos-subtitle">{{ isPressed ? '松开确认' : '长按3秒触发' }}</span>
            </div>
            
            <div class="sos-description">
              <el-icon :size="24"><Warning /></el-icon>
              <p>长按 SOS 按钮可触发紧急求助</p>
              <p class="small-text">触发后将自动通知紧急联系人和附近救援服务</p>
            </div>
          </div>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <span class="card-title">
              <el-icon><Location /></el-icon> 当前位置
            </span>
          </template>
          
          <div class="location-content">
            <div v-if="currentLocation" class="location-info">
              <div class="location-coords">
                <span>纬度: {{ currentLocation.latitude }}</span>
                <span>经度: {{ currentLocation.longitude }}</span>
              </div>
              <div class="location-address">
                <el-icon><MapLocation /></el-icon>
                {{ currentLocation.address || '正在获取地址...' }}
              </div>
            </div>
            <div v-else class="location-placeholder">
              <el-icon :size="48"><MapLocation /></el-icon>
              <p>点击下方按钮获取当前位置</p>
              <el-button type="primary" @click="getCurrentLocation">
                <el-icon><Location /></el-icon> 获取位置
              </el-button>
            </div>
          </div>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <span class="card-title">
              <el-icon><Phone /></el-icon> 快速拨打电话
            </span>
          </template>
          
          <el-row :gutter="15" class="phone-grid">
            <el-col :xs="12" :sm="6">
              <div class="phone-item danger" @click="makeCall('110')">
                <el-icon :size="32"><PoliceCar /></el-icon>
                <span class="phone-name">报警</span>
                <span class="phone-number">110</span>
              </div>
            </el-col>
            <el-col :xs="12" :sm="6">
              <div class="phone-item success" @click="makeCall('120')">
                <el-icon :size="32"><FirstAidKit /></el-icon>
                <span class="phone-name">急救</span>
                <span class="phone-number">120</span>
              </div>
            </el-col>
            <el-col :xs="12" :sm="6">
              <div class="phone-item warning" @click="makeCall('119')">
                <el-icon :size="32"><Fire /></el-icon>
                <span class="phone-name">火警</span>
                <span class="phone-number">119</span>
              </div>
            </el-col>
            <el-col :xs="12" :sm="6">
              <div class="phone-item primary" @click="makeCall('4008888888')">
                <el-icon :size="32"><Service /></el-icon>
                <span class="phone-name">道路救援</span>
                <span class="phone-number">400-888-8888</span>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
      
      <el-col :md="8" :sm="24">
        <el-card class="contacts-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><User /></el-icon> 紧急联系人
              </span>
              <el-button type="primary" text @click="goToContacts">
                管理 <el-icon><Edit /></el-icon>
              </el-button>
            </div>
          </template>
          
          <div v-if="primaryContact" class="primary-contact">
            <el-avatar :size="64" class="contact-avatar">
              <el-icon :size="36"><User /></el-icon>
            </el-avatar>
            <div class="contact-info">
              <div class="contact-name">
                {{ primaryContact.name }}
                <el-tag type="danger" size="small" effect="dark">主要联系人</el-tag>
              </div>
              <div class="contact-relation">{{ getRelationText(primaryContact.relationship) }}</div>
              <div class="contact-phone">
                <el-icon><Phone /></el-icon>
                {{ primaryContact.phone }}
              </div>
            </div>
            <el-button type="primary" size="large" @click="makeCall(primaryContact.phone)">
              <el-icon><Phone /></el-icon> 拨打电话
            </el-button>
          </div>
          
          <div v-else class="no-contacts">
            <el-icon :size="48"><User /></el-icon>
            <p>暂未设置紧急联系人</p>
            <el-button type="primary" @click="goToContacts">
              <el-icon><Plus /></el-icon> 添加联系人
            </el-button>
          </div>
          
          <el-divider v-if="otherContacts.length > 0">其他联系人</el-divider>
          
          <div v-if="otherContacts.length > 0" class="other-contacts">
            <div 
              v-for="contact in otherContacts" 
              :key="contact.id" 
              class="other-contact-item"
              @click="makeCall(contact.phone)"
            >
              <el-avatar :size="40" class="small-avatar">
                <el-icon><User /></el-icon>
              </el-avatar>
              <div class="other-contact-info">
                <div class="other-contact-name">{{ contact.name }}</div>
                <div class="other-contact-phone">
                  <el-icon><Phone /></el-icon>
                  {{ contact.phone }}
                </div>
              </div>
              <el-button type="primary" text>
                <el-icon><Phone /></el-icon>
              </el-button>
            </div>
          </div>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <span class="card-title">
              <el-icon><Document /></el-icon> 最近警报记录
            </span>
          </template>
          
          <el-timeline v-if="recentAlerts.length > 0">
            <el-timeline-item
              v-for="alert in recentAlerts"
              :key="alert.id"
              :type="getAlertType(alert.alert_type)"
              :timestamp="formatTime(alert.created_at)"
            >
              <div class="alert-item">
                <div class="alert-type">{{ getAlertTypeText(alert.alert_type) }}</div>
                <div class="alert-status">
                  <el-tag :type="getAlertStatusType(alert.status)" size="small">
                    {{ getAlertStatusText(alert.status) }}
                  </el-tag>
                </div>
              </div>
            </el-timeline-item>
          </el-timeline>
          
          <el-empty v-else description="暂无警报记录" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getEmergencyContacts, getPrimaryContact, triggerSOS, getAlertHistory } from '@/api/emergency'

const router = useRouter()

const isPressed = ref(false)
const pressTimer = ref(null)
const currentLocation = ref(null)
const emergencyContacts = ref([])
const recentAlerts = ref([])

const primaryContact = computed(() => {
  return emergencyContacts.value.find(c => c.is_primary) || null
})

const otherContacts = computed(() => {
  return emergencyContacts.value.filter(c => !c.is_primary)
})

const goToContacts = () => router.push('/emergency-contacts')

const getRelationText = (relation) => {
  const map = {
    parent: '父母',
    spouse: '配偶',
    sibling: '兄弟姐妹',
    friend: '朋友',
    colleague: '同事',
    other: '其他'
  }
  return map[relation] || relation
}

const getAlertType = (type) => {
  const map = {
    accident: 'danger',
    medical: 'success',
    breakdown: 'warning',
    security: 'info',
    other: ''
  }
  return map[type] || ''
}

const getAlertTypeText = (type) => {
  const map = {
    accident: '交通事故',
    medical: '医疗紧急',
    breakdown: '车辆故障',
    security: '安全威胁',
    other: '其他紧急情况'
  }
  return map[type] || type
}

const getAlertStatusType = (status) => {
  const map = {
    triggered: 'danger',
    acknowledged: 'warning',
    dispatched: 'info',
    in_progress: 'warning',
    resolved: 'success',
    cancelled: 'info',
    false_alarm: ''
  }
  return map[status] || ''
}

const getAlertStatusText = (status) => {
  const map = {
    triggered: '已触发',
    acknowledged: '已确认',
    dispatched: '已派单',
    in_progress: '救援中',
    resolved: '已解决',
    cancelled: '已取消',
    false_alarm: '误报'
  }
  return map[status] || status
}

const formatTime = (time) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN')
}

const onSosPress = () => {
  isPressed.value = true
  pressTimer.value = setTimeout(() => {
    triggerSOSAlert()
  }, 3000)
}

const onSosRelease = () => {
  isPressed.value = false
  if (pressTimer.value) {
    clearTimeout(pressTimer.value)
    pressTimer.value = null
  }
}

const triggerSOSAlert = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要触发紧急求助吗？',
      '紧急求助确认',
      {
        confirmButtonText: '确定触发',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    const sosData = {
      latitude: currentLocation.value?.latitude || 39.9042,
      longitude: currentLocation.value?.longitude || 116.4074,
      alert_type: 'other'
    }
    
    await triggerSOS(sosData)
    ElMessage.success('SOS警报已触发，正在联系紧急联系人...')
    
    fetchRecentAlerts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('触发警报失败')
    }
  }
}

const getCurrentLocation = () => {
  if ('geolocation' in navigator) {
    navigator.geolocation.getCurrentPosition(
      (position) => {
        currentLocation.value = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
          address: '北京市朝阳区'
        }
        ElMessage.success('位置获取成功')
      },
      (error) => {
        ElMessage.error('无法获取位置: ' + error.message)
      }
    )
  } else {
    ElMessage.error('您的浏览器不支持地理定位')
  }
}

const makeCall = (phoneNumber) => {
  window.location.href = `tel:${phoneNumber}`
}

const fetchEmergencyContacts = async () => {
  try {
    const res = await getEmergencyContacts()
    emergencyContacts.value = res.data?.results || res.data || []
  } catch (error) {
    console.error('获取紧急联系人失败:', error)
  }
}

const fetchRecentAlerts = async () => {
  try {
    const res = await getAlertHistory(7)
    recentAlerts.value = (res.data || []).slice(0, 5)
  } catch (error) {
    console.error('获取警报记录失败:', error)
  }
}

onMounted(() => {
  fetchEmergencyContacts()
  fetchRecentAlerts()
})
</script>

<style lang="scss" scoped>
.emergency-container {
  .sos-card {
    .sos-content {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 40px 20px;
    }
    
    .sos-button {
      width: 180px;
      height: 180px;
      border-radius: 50%;
      background: linear-gradient(135deg, #F56C6C 0%, #C0341D 100%);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      box-shadow: 0 8px 25px rgba(245, 108, 108, 0.4);
      transition: all 0.3s;
      user-select: none;
      
      &:hover {
        transform: scale(1.05);
        box-shadow: 0 12px 35px rgba(245, 108, 108, 0.5);
      }
      
      &.pressed {
        transform: scale(0.95);
        background: linear-gradient(135deg, #C0341D 0%, #8B1A1A 100%);
        animation: pulse 0.5s infinite;
      }
      
      .sos-text {
        font-size: 48px;
        font-weight: 800;
        color: #fff;
        line-height: 1;
      }
      
      .sos-subtitle {
        font-size: 14px;
        color: rgba(255, 255, 255, 0.8);
        margin-top: 8px;
      }
    }
    
    .sos-description {
      margin-top: 30px;
      text-align: center;
      color: #909399;
      
      .el-icon {
        color: #F56C6C;
        margin-bottom: 10px;
      }
      
      p {
        margin: 5px 0;
      }
      
      .small-text {
        font-size: 12px;
        color: #C0C4CC;
      }
    }
  }
  
  @keyframes pulse {
    0%, 100% { box-shadow: 0 0 0 0 rgba(245, 108, 108, 0.4); }
    50% { box-shadow: 0 0 0 20px rgba(245, 108, 108, 0); }
  }
  
  .section-card {
    :deep(.el-card__header) {
      .card-title {
        display: flex;
        align-items: center;
        
        .el-icon {
          margin-right: 8px;
        }
      }
    }
  }
  
  .location-content {
    .location-coords {
      display: flex;
      gap: 20px;
      margin-bottom: 15px;
      font-family: monospace;
      color: #606266;
    }
    
    .location-address {
      display: flex;
      align-items: center;
      font-size: 14px;
      color: #303133;
      
      .el-icon {
        margin-right: 8px;
        color: #409EFF;
      }
    }
    
    .location-placeholder {
      text-align: center;
      padding: 30px;
      color: #909399;
      
      .el-icon {
        color: #C0C4CC;
        margin-bottom: 15px;
      }
      
      p {
        margin-bottom: 15px;
      }
    }
  }
  
  .phone-grid {
    .phone-item {
      text-align: center;
      padding: 20px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.3s;
      
      &:hover {
        transform: translateY(-4px);
      }
      
      .el-icon {
        margin-bottom: 10px;
      }
      
      .phone-name {
        display: block;
        font-size: 14px;
        font-weight: 500;
        margin-bottom: 5px;
      }
      
      .phone-number {
        display: block;
        font-size: 16px;
        font-weight: 600;
      }
      
      &.danger {
        background: rgba(245, 108, 108, 0.1);
        color: #F56C6C;
        
        &:hover {
          background: rgba(245, 108, 108, 0.2);
        }
      }
      
      &.success {
        background: rgba(103, 194, 58, 0.1);
        color: #67C23A;
        
        &:hover {
          background: rgba(103, 194, 58, 0.2);
        }
      }
      
      &.warning {
        background: rgba(230, 162, 60, 0.1);
        color: #E6A23C;
        
        &:hover {
          background: rgba(230, 162, 60, 0.2);
        }
      }
      
      &.primary {
        background: rgba(64, 158, 255, 0.1);
        color: #409EFF;
        
        &:hover {
          background: rgba(64, 158, 255, 0.2);
        }
      }
    }
  }
  
  .contacts-card {
    :deep(.el-card__header) {
      .card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        
        .card-title {
          display: flex;
          align-items: center;
          
          .el-icon {
            margin-right: 8px;
          }
        }
      }
    }
    
    .primary-contact {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      padding: 20px 0;
      
      .contact-avatar {
        margin-bottom: 15px;
        background: #409EFF;
      }
      
      .contact-info {
        margin-bottom: 15px;
        
        .contact-name {
          font-size: 18px;
          font-weight: 600;
          color: #303133;
          
          .el-tag {
            margin-left: 10px;
          }
        }
        
        .contact-relation {
          font-size: 12px;
          color: #909399;
          margin-top: 5px;
        }
        
        .contact-phone {
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 16px;
          font-weight: 500;
          color: #409EFF;
          margin-top: 10px;
          
          .el-icon {
            margin-right: 5px;
          }
        }
      }
    }
    
    .no-contacts {
      text-align: center;
      padding: 40px 0;
      color: #909399;
      
      .el-icon {
        color: #C0C4CC;
        margin-bottom: 15px;
      }
      
      p {
        margin-bottom: 15px;
      }
    }
    
    .other-contacts {
      .other-contact-item {
        display: flex;
        align-items: center;
        padding: 10px;
        border-radius: 4px;
        cursor: pointer;
        transition: background 0.3s;
        
        &:hover {
          background: #F5F7FA;
        }
        
        .small-avatar {
          margin-right: 12px;
          background: #E4E7ED;
        }
        
        .other-contact-info {
          flex: 1;
          
          .other-contact-name {
            font-size: 14px;
            font-weight: 500;
            color: #303133;
          }
          
          .other-contact-phone {
            font-size: 12px;
            color: #909399;
            margin-top: 2px;
            
            .el-icon {
              margin-right: 4px;
            }
          }
        }
      }
    }
  }
  
  .alert-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .alert-type {
      font-size: 14px;
      font-weight: 500;
    }
  }
}
</style>
