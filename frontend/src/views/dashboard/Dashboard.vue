<template>
  <div class="dashboard-container">
    <el-row :gutter="20" class="stat-cards">
      <el-col :xs="12" :sm="6">
        <div class="stat-card vehicle-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ stats.vehicleCount }}</div>
              <div class="stat-label">我的车辆</div>
            </div>
            <div class="stat-icon">
              <el-icon :size="40"><Van /></el-icon>
            </div>
          </div>
        </div>
      </el-col>
      
      <el-col :xs="12" :sm="6">
        <div class="stat-card safety-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value score-value">{{ stats.safetyScore }}<span class="score-unit">分</span></div>
              <div class="stat-label">安全评分</div>
              <el-progress 
                :percentage="stats.safetyScore" 
                :color="getScoreColor(stats.safetyScore)"
                :stroke-width="6"
              />
            </div>
          </div>
        </div>
      </el-col>
      
      <el-col :xs="12" :sm="6">
        <div class="stat-card credit-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value credit-value">{{ stats.creditScore }}<span class="score-unit">分</span></div>
              <div class="stat-label">动态信用分</div>
              <div class="credit-rating" :class="getCreditClass(stats.creditScore)">
                {{ getCreditRating(stats.creditScore) }}
              </div>
            </div>
            <div class="stat-icon">
              <el-icon :size="40"><Coin /></el-icon>
            </div>
          </div>
        </div>
      </el-col>
      
      <el-col :xs="12" :sm="6">
        <div class="stat-card order-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-value">{{ stats.activeOrders }}</div>
              <div class="stat-label">进行中订单</div>
            </div>
            <div class="stat-icon">
              <el-icon :size="40"><Document /></el-icon>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" class="main-content">
      <el-col :lg="16" :md="14" :sm="24">
        <el-card class="section-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><TrendCharts /></el-icon>
                车辆状态监测
              </span>
              <el-button type="primary" text @click="goToSensorMonitor">
                查看详情 <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          
          <el-row :gutter="15" v-if="vehicles.length > 0">
            <el-col :md="12" :sm="24" v-for="vehicle in vehicles" :key="vehicle.id">
              <div class="vehicle-monitor-card" @click="goToVehicleDetail(vehicle.id)">
                <div class="vehicle-header">
                  <div class="vehicle-info">
                    <span class="plate-number">{{ vehicle.plate_number }}</span>
                    <span class="vehicle-name">{{ vehicle.brand }} {{ vehicle.model }}</span>
                  </div>
                  <el-tag :type="getVehicleStatusType(vehicle.status)" effect="dark">
                    {{ getVehicleStatusText(vehicle.status) }}
                  </el-tag>
                </div>
                
                <div class="vehicle-status">
                  <div class="status-item">
                    <el-icon class="status-icon" :color="#409EFF"><Battery /></el-icon>
                    <div class="status-info">
                      <div class="status-label">电池电量</div>
                      <div class="status-value">
                        <el-progress 
                          :percentage="vehicle.battery?.state_of_charge || 85" 
                          :stroke-width="8"
                          :text-inside="true"
                        />
                      </div>
                    </div>
                  </div>
                  
                  <div class="status-item">
                    <el-icon class="status-icon" :color="#67C23A"><Odometer /></el-icon>
                    <div class="status-info">
                      <div class="status-label">里程数</div>
                      <div class="status-value mileage">{{ vehicle.mileage.toLocaleString() }} <span>km</span></div>
                    </div>
                  </div>
                </div>
                
                <div class="tire-status" v-if="vehicle.tirePressures">
                  <div class="tire-grid">
                    <div 
                      class="tire-item" 
                      :class="{ abnormal: !tp.is_normal }"
                      v-for="(tp, key) in vehicle.tirePressures" 
                      :key="key"
                    >
                      <el-icon :size="16" :color="tp.is_normal ? '#67C23A' : '#F56C6C'">
                        <WarningFilled v-if="!tp.is_normal" />
                        <CircleCheck v-else />
                      </el-icon>
                      <span>{{ tp.pressure }} bar</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
          
          <el-empty v-else description="暂无车辆数据，请先添加车辆">
            <el-button type="primary" @click="goToAddVehicle">添加车辆</el-button>
          </el-empty>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <div class="card-header">
              <span class="card-title">
                <el-icon><Calendar /></el-icon>
                即将开始的活动
              </span>
              <el-button type="primary" text @click="goToEvents">
                查看全部 <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          
          <el-timeline v-if="upcomingEvents.length > 0">
            <el-timeline-item
              v-for="event in upcomingEvents"
              :key="event.id"
              :type="event.is_featured ? 'primary' : ''"
              :timestamp="formatDateTime(event.start_time)"
              placement="top"
            >
              <el-card class="event-card" shadow="hover" @click="goToEventDetail(event.id)">
                <div class="event-content">
                  <div class="event-title">
                    <el-tag v-if="event.is_featured" type="danger" effect="dark" size="small">推荐</el-tag>
                    {{ event.title }}
                  </div>
                  <div class="event-info">
                    <span><el-icon><Location /></el-icon> {{ event.location }}</span>
                    <span><el-icon><User /></el-icon> {{ event.current_participants }}/{{ event.max_participants }} 人</span>
                  </div>
                </div>
                <div class="event-price">
                  <span v-if="event.is_free" class="free-tag">免费</span>
                  <span v-else class="price-tag">¥{{ event.price }}</span>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
          
          <el-empty v-else description="暂无即将开始的活动" :image-size="60" />
        </el-card>
      </el-col>
      
      <el-col :lg="8" :md="10" :sm="24">
        <el-card class="section-card emergency-card">
          <div class="emergency-content">
            <el-icon class="emergency-icon" :size="48"><Warning /></el-icon>
            <div class="emergency-text">
              <h3>紧急求助</h3>
              <p>遇到紧急情况，一键发送求救信号</p>
            </div>
            <el-button type="danger" size="large" @click="goToEmergency">
              <el-icon><Siren /></el-icon> SOS求助
            </el-button>
          </div>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <span class="card-title">
              <el-icon><DataLine /></el-icon>
              安全评分趋势
            </span>
          </template>
          
          <div ref="chartRef" class="chart-container"></div>
        </el-card>
        
        <el-card class="section-card mt-20">
          <template #header>
            <span class="card-title">
              <el-icon><Lightning /></el-icon>
              节能建议
            </span>
          </template>
          
          <div class="suggestion-list">
            <div class="suggestion-item" v-for="(suggestion, index) in energySuggestions" :key="index">
              <div class="suggestion-header">
                <el-tag :type="getPriorityType(suggestion.priority)" size="small">
                  {{ getPriorityText(suggestion.priority) }}
                </el-tag>
                <span class="saving-tag">预计节省 {{ suggestion.expected_saving_percent }}%</span>
              </div>
              <div class="suggestion-title">{{ suggestion.title }}</div>
              <div class="suggestion-desc">{{ suggestion.description }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import { getVehicleList } from '@/api/vehicle'
import { getUpcomingEvents } from '@/api/community'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const chartRef = ref(null)

const stats = reactive({
  vehicleCount: 0,
  safetyScore: 85,
  creditScore: userStore.creditScore || 92,
  activeOrders: 0
})

const vehicles = ref([])
const upcomingEvents = ref([])
const energySuggestions = ref([
  {
    priority: 'high',
    expected_saving_percent: 12,
    title: '减少急加速行为',
    description: '检测到近期存在多次急加速行为，平稳加速可节省约10-15%的燃油消耗。'
  },
  {
    priority: 'medium',
    expected_saving_percent: 3,
    title: '定期检查轮胎气压',
    description: '正确的轮胎气压可提高燃油效率约3%，建议每月检查一次。'
  }
])

const goToSensorMonitor = () => router.push('/sensor-monitor')
const goToAddVehicle = () => router.push('/vehicles/add')
const goToVehicleDetail = (id) => router.push(`/vehicles/${id}`)
const goToEvents = () => router.push('/events')
const goToEventDetail = (id) => router.push(`/events/${id}`)
const goToEmergency = () => router.push('/emergency')

const getVehicleStatusType = (status) => {
  const map = {
    available: 'success',
    in_use: 'warning',
    maintenance: 'danger',
    unavailable: 'info'
  }
  return map[status] || 'info'
}

const getVehicleStatusText = (status) => {
  const map = {
    available: '可用',
    in_use: '使用中',
    maintenance: '维护中',
    unavailable: '不可用'
  }
  return map[status] || '未知'
}

const getScoreColor = (score) => {
  if (score >= 90) return '#67C23A'
  if (score >= 75) return '#409EFF'
  if (score >= 60) return '#E6A23C'
  return '#F56C6C'
}

const getCreditRating = (score) => {
  if (score >= 90) return '优秀'
  if (score >= 80) return '良好'
  if (score >= 70) return '一般'
  return '需改进'
}

const getCreditClass = (score) => {
  if (score >= 90) return 'excellent'
  if (score >= 80) return 'good'
  if (score >= 70) return 'fair'
  return 'poor'
}

const getPriorityType = (priority) => {
  const map = { high: 'danger', medium: 'warning', low: 'success' }
  return map[priority] || 'info'
}

const getPriorityText = (priority) => {
  const map = { high: '高优先级', medium: '中优先级', low: '低优先级' }
  return map[priority] || priority
}

const formatDateTime = (date) => {
  return dayjs(date).format('MM-DD HH:mm')
}

const initChart = () => {
  if (!chartRef.value) return
  
  const chart = echarts.init(chartRef.value)
  
  const dates = []
  const scores = []
  for (let i = 6; i >= 0; i--) {
    dates.push(dayjs().subtract(i, 'day').format('MM-DD'))
    scores.push(Math.floor(Math.random() * 20) + 75)
  }
  
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLabel: {
        fontSize: 10
      }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLabel: {
        formatter: '{value}分'
      }
    },
    series: [
      {
        name: '安全评分',
        type: 'line',
        smooth: true,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        lineStyle: {
          color: '#409EFF',
          width: 2
        },
        itemStyle: {
          color: '#409EFF'
        },
        data: scores
      }
    ]
  }
  
  chart.setOption(option)
  
  window.addEventListener('resize', () => {
    chart.resize()
  })
}

const fetchData = async () => {
  try {
    const vehicleRes = await getVehicleList()
    vehicles.value = vehicleRes.data?.results || vehicleRes.data || []
    stats.vehicleCount = vehicles.value.length
    
    vehicles.value.forEach(v => {
      v.tirePressures = {
        fl: { pressure: 2.5, is_normal: true },
        fr: { pressure: 2.4, is_normal: true },
        rl: { pressure: 2.5, is_normal: true },
        rr: { pressure: 2.6, is_normal: false }
      }
      v.battery = { state_of_charge: 85 }
    })
    
    const eventsRes = await getUpcomingEvents()
    upcomingEvents.value = eventsRes.data || []
  } catch (error) {
    console.error('获取数据失败:', error)
  }
}

onMounted(() => {
  fetchData()
  nextTick(() => {
    initChart()
  })
})
</script>

<style lang="scss" scoped>
.dashboard-container {
  padding: 0;
}

.stat-cards {
  margin-bottom: 20px;
  
  .stat-card {
    border-radius: 8px;
    padding: 20px;
    color: #fff;
    
    .stat-content {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    
    .stat-value {
      font-size: 28px;
      font-weight: 600;
      margin-bottom: 5px;
      
      .score-unit {
        font-size: 14px;
        font-weight: normal;
        margin-left: 4px;
      }
    }
    
    .stat-label {
      font-size: 14px;
      opacity: 0.9;
    }
    
    .stat-icon {
      opacity: 0.8;
    }
    
    .credit-value {
      font-size: 32px;
    }
    
    .credit-rating {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
      margin-top: 5px;
      
      &.excellent { background: rgba(103, 194, 58, 0.2); color: #67C23A; }
      &.good { background: rgba(64, 158, 255, 0.2); color: #409EFF; }
      &.fair { background: rgba(230, 162, 60, 0.2); color: #E6A23C; }
      &.poor { background: rgba(245, 108, 108, 0.2); color: #F56C6C; }
    }
    
    .el-progress {
      margin-top: 10px;
    }
  }
  
  .vehicle-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  }
  
  .safety-card {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  }
  
  .credit-card {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  }
  
  .order-card {
    background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  }
}

.section-card {
  :deep(.el-card__header) {
    padding: 15px 20px;
    
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    
    .card-title {
      font-size: 16px;
      font-weight: 600;
      display: flex;
      align-items: center;
      
      .el-icon {
        margin-right: 8px;
      }
    }
  }
}

.mt-20 {
  margin-top: 20px;
}

.vehicle-monitor-card {
  border: 1px solid #EBEEF5;
  border-radius: 8px;
  padding: 15px;
  cursor: pointer;
  transition: all 0.3s;
  
  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    border-color: #409EFF;
  }
  
  .vehicle-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 15px;
    
    .plate-number {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }
    
    .vehicle-name {
      display: block;
      font-size: 12px;
      color: #909399;
      margin-top: 2px;
    }
  }
  
  .vehicle-status {
    display: flex;
    gap: 20px;
    margin-bottom: 15px;
    
    .status-item {
      display: flex;
      align-items: center;
      
      .status-icon {
        margin-right: 10px;
      }
      
      .status-label {
        font-size: 12px;
        color: #909399;
      }
      
      .status-value {
        font-size: 14px;
        font-weight: 500;
        
        .mileage {
          color: #67C23A;
          
          span {
            font-size: 12px;
            color: #909399;
          }
        }
      }
    }
  }
  
  .tire-status {
    .tire-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      text-align: center;
      
      .tire-item {
        padding: 8px;
        border-radius: 4px;
        background: #F5F7FA;
        font-size: 12px;
        
        &.abnormal {
          background: rgba(245, 108, 108, 0.1);
          color: #F56C6C;
        }
        
        .el-icon {
          margin-bottom: 4px;
        }
      }
    }
  }
}

.emergency-card {
  background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
  border: none;
  
  .emergency-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    color: #fff;
    
    .emergency-icon {
      margin-bottom: 15px;
      animation: pulse 2s infinite;
    }
    
    .emergency-text {
      margin-bottom: 20px;
      
      h3 {
        font-size: 18px;
        margin-bottom: 8px;
      }
      
      p {
        font-size: 13px;
        opacity: 0.9;
      }
    }
    
    .el-button {
      background: #fff;
      border-color: #fff;
      color: #F56C6C;
      font-weight: 600;
      
      &:hover {
        background: rgba(255, 255, 255, 0.9);
      }
    }
  }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.chart-container {
  height: 200px;
}

.event-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  
  .event-content {
    flex: 1;
    
    .event-title {
      font-size: 14px;
      font-weight: 500;
      color: #303133;
      margin-bottom: 8px;
      
      .el-tag {
        margin-right: 8px;
      }
    }
    
    .event-info {
      display: flex;
      gap: 15px;
      font-size: 12px;
      color: #909399;
      
      span {
        display: flex;
        align-items: center;
        
        .el-icon {
          margin-right: 4px;
        }
      }
    }
  }
  
  .event-price {
    .free-tag {
      color: #67C23A;
      font-weight: 600;
    }
    
    .price-tag {
      color: #F56C6C;
      font-size: 18px;
      font-weight: 600;
    }
  }
}

.suggestion-list {
  .suggestion-item {
    padding: 15px;
    border-bottom: 1px solid #EBEEF5;
    
    &:last-child {
      border-bottom: none;
    }
    
    .suggestion-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      
      .saving-tag {
        font-size: 12px;
        color: #67C23A;
      }
    }
    
    .suggestion-title {
      font-size: 14px;
      font-weight: 500;
      color: #303133;
      margin-bottom: 5px;
    }
    
    .suggestion-desc {
      font-size: 12px;
      color: #909399;
      line-height: 1.6;
    }
  }
}
</style>
