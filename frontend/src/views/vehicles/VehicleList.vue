<template>
  <div class="vehicle-list-container">
    <div class="page-header">
      <h2 class="page-title">我的车辆</h2>
      <el-button type="primary" @click="goToAdd">
        <el-icon><Plus /></el-icon> 添加车辆
      </el-button>
    </div>
    
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="品牌">
          <el-input v-model="searchForm.brand" placeholder="请输入品牌" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
            <el-option label="可用" value="available" />
            <el-option label="使用中" value="in_use" />
            <el-option label="维护中" value="maintenance" />
            <el-option label="不可用" value="unavailable" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon> 搜索
          </el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <div v-if="vehicles.length > 0" class="vehicle-grid">
      <el-card
        v-for="vehicle in vehicles"
        :key="vehicle.id"
        shadow="hover"
        class="vehicle-card"
        @click="goToDetail(vehicle.id)"
      >
        <div class="vehicle-header">
          <div class="vehicle-info">
            <span class="plate-number">{{ vehicle.plate_number }}</span>
            <span class="vehicle-name">{{ vehicle.brand }} {{ vehicle.model }}</span>
            <span class="vehicle-year">{{ vehicle.year }}年</span>
          </div>
          <el-tag :type="getStatusType(vehicle.status)" effect="dark" size="small">
            {{ getStatusText(vehicle.status) }}
          </el-tag>
        </div>
        
        <el-divider />
        
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-label">里程</div>
              <div class="stat-value">{{ vehicle.mileage?.toLocaleString() || 0 }} <span>km</span></div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-label">燃料类型</div>
              <div class="stat-value">{{ getFuelTypeText(vehicle.fuel_type) }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="stat-item">
              <div class="stat-label">变速箱</div>
              <div class="stat-value">{{ getTransmissionText(vehicle.transmission) }}</div>
            </div>
          </el-col>
        </el-row>
        
        <el-divider />
        
        <div class="vehicle-actions">
          <el-button type="primary" text size="small" @click.stop="goToDetail(vehicle.id)">
            <el-icon><View /></el-icon> 查看详情
          </el-button>
          <el-button type="primary" text size="small" @click.stop="editVehicle(vehicle.id)">
            <el-icon><Edit /></el-icon> 编辑
          </el-button>
          <el-button type="danger" text size="small" @click.stop="deleteVehicle(vehicle)">
            <el-icon><Delete /></el-icon> 删除
          </el-button>
        </div>
      </el-card>
    </div>
    
    <el-empty v-else description="暂无车辆数据" class="empty-vehicle">
      <el-button type="primary" @click="goToAdd">添加车辆</el-button>
    </el-empty>
    
    <div v-if="total > pageSize" class="pagination-container">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getVehicleList, deleteVehicle as apiDeleteVehicle } from '@/api/vehicle'

const router = useRouter()

const searchForm = reactive({
  brand: '',
  status: ''
})

const vehicles = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)
const loading = ref(false)

const goToAdd = () => router.push('/vehicles/add')
const goToDetail = (id) => router.push(`/vehicles/${id}`)
const editVehicle = (id) => router.push(`/vehicles/edit/${id}`)

const getStatusType = (status) => {
  const map = {
    available: 'success',
    in_use: 'warning',
    maintenance: 'danger',
    unavailable: 'info'
  }
  return map[status] || 'info'
}

const getStatusText = (status) => {
  const map = {
    available: '可用',
    in_use: '使用中',
    maintenance: '维护中',
    unavailable: '不可用'
  }
  return map[status] || '未知'
}

const getFuelTypeText = (type) => {
  const map = {
    gasoline: '汽油',
    diesel: '柴油',
    electric: '纯电动',
    hybrid: '混合动力',
    hydrogen: '氢能源'
  }
  return map[type] || type
}

const getTransmissionText = (type) => {
  const map = {
    manual: '手动挡',
    automatic: '自动挡'
  }
  return map[type] || type
}

const fetchVehicles = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      ...searchForm
    }
    const res = await getVehicleList(params)
    vehicles.value = res.data?.results || res.data || []
    total.value = res.data?.count || vehicles.value.length
  } catch (error) {
    ElMessage.error('获取车辆列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  fetchVehicles()
}

const resetSearch = () => {
  searchForm.brand = ''
  searchForm.status = ''
  currentPage.value = 1
  fetchVehicles()
}

const handleSizeChange = (val) => {
  pageSize.value = val
  fetchVehicles()
}

const handleCurrentChange = (val) => {
  currentPage.value = val
  fetchVehicles()
}

const deleteVehicle = async (vehicle) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除车辆 ${vehicle.plate_number} 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await apiDeleteVehicle(vehicle.id)
    ElMessage.success('删除成功')
    fetchVehicles()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

onMounted(() => {
  fetchVehicles()
})
</script>

<style lang="scss" scoped>
.vehicle-list-container {
  padding: 0;
}

.search-card {
  margin-bottom: 20px;
}

.vehicle-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 20px;
}

.vehicle-card {
  cursor: pointer;
  transition: all 0.3s;
  
  &:hover {
    transform: translateY(-4px);
  }
  
  .vehicle-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    
    .vehicle-info {
      .plate-number {
        display: block;
        font-size: 18px;
        font-weight: 600;
        color: #303133;
      }
      
      .vehicle-name {
        display: block;
        font-size: 14px;
        color: #606266;
        margin-top: 4px;
      }
      
      .vehicle-year {
        display: block;
        font-size: 12px;
        color: #909399;
        margin-top: 2px;
      }
    }
  }
  
  .stat-item {
    text-align: center;
    
    .stat-label {
      font-size: 12px;
      color: #909399;
      margin-bottom: 4px;
    }
    
    .stat-value {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
      
      span {
        font-size: 12px;
        font-weight: normal;
        color: #909399;
      }
    }
  }
  
  .vehicle-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
  }
}

.empty-vehicle {
  padding: 60px 0;
}
</style>
