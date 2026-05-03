<template>
  <div class="vehicle-form-container">
    <div class="page-header">
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
      <h2 class="page-title">{{ isEdit ? '编辑车辆' : '添加车辆' }}</h2>
    </div>
    
    <el-card class="form-card">
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-width="120px"
        class="vehicle-form"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="车牌号" prop="plate_number">
              <el-input v-model="formData.plate_number" placeholder="请输入车牌号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="车架号(VIN)" prop="vin">
              <el-input v-model="formData.vin" placeholder="请输入17位车架号" maxlength="17" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="品牌" prop="brand">
              <el-input v-model="formData.brand" placeholder="请输入品牌" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="型号" prop="model">
              <el-input v-model="formData.model" placeholder="请输入型号" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="出厂年份" prop="year">
              <el-date-picker
                v-model="formData.year"
                type="year"
                placeholder="选择年份"
                value-format="YYYY"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="颜色" prop="color">
              <el-input v-model="formData.color" placeholder="请输入颜色" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="燃料类型" prop="fuel_type">
              <el-select v-model="formData.fuel_type" placeholder="请选择燃料类型" style="width: 100%">
                <el-option label="汽油" value="gasoline" />
                <el-option label="柴油" value="diesel" />
                <el-option label="纯电动" value="electric" />
                <el-option label="混合动力" value="hybrid" />
                <el-option label="氢能源" value="hydrogen" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="变速箱" prop="transmission">
              <el-select v-model="formData.transmission" placeholder="请选择变速箱类型" style="width: 100%">
                <el-option label="手动挡" value="manual" />
                <el-option label="自动挡" value="automatic" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="里程数(公里)" prop="mileage">
              <el-input-number v-model="formData.mileage" :min="0" :precision="1" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="座位数" prop="seating_capacity">
              <el-input-number v-model="formData.seating_capacity" :min="1" :max="20" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="注册日期" prop="registration_date">
              <el-date-picker
                v-model="formData.registration_date"
                type="date"
                placeholder="选择注册日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="formData.status" placeholder="请选择状态" style="width: 100%">
                <el-option label="可用" value="available" />
                <el-option label="使用中" value="in_use" />
                <el-option label="维护中" value="maintenance" />
                <el-option label="不可用" value="unavailable" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="保险到期日" prop="insurance_expiry">
              <el-date-picker
                v-model="formData.insurance_expiry"
                type="date"
                placeholder="选择保险到期日"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="年检到期日" prop="inspection_expiry">
              <el-date-picker
                v-model="formData.inspection_expiry"
                type="date"
                placeholder="选择年检到期日"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="是否智能车辆">
          <el-switch v-model="formData.is_smart_vehicle" />
          <span class="form-hint">智能车辆可集成物联网设备进行实时监测</span>
        </el-form-item>
        
        <el-form-item v-if="formData.is_smart_vehicle" label="物联网设备ID">
          <el-input v-model="formData.iot_device_id" placeholder="请输入物联网设备ID" />
        </el-form-item>
        
        <el-divider content-position="left">高级设置</el-divider>
        
        <el-form-item label="车辆照片">
          <el-upload
            class="avatar-uploader"
            action="#"
            :show-file-list="false"
            :auto-upload="false"
            :on-change="handleFileChange"
          >
            <img v-if="imageUrl" :src="imageUrl" class="avatar" />
            <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
          </el-upload>
          <div class="upload-tip">支持 JPG、PNG 格式，建议尺寸 400x300</div>
        </el-form-item>
        
        <el-form-item class="form-actions">
          <el-button type="primary" :loading="loading" @click="handleSubmit">
            <el-icon><Check /></el-icon> 保存
          </el-button>
          <el-button @click="goBack">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { createVehicle, updateVehicle, getVehicleDetail } from '@/api/vehicle'

const route = useRoute()
const router = useRouter()

const formRef = ref(null)
const loading = ref(false)
const imageUrl = ref('')

const isEdit = computed(() => !!route.params.id)

const formData = reactive({
  plate_number: '',
  vin: '',
  brand: '',
  model: '',
  year: null,
  color: '',
  fuel_type: 'gasoline',
  transmission: 'automatic',
  mileage: 0,
  seating_capacity: 5,
  registration_date: null,
  insurance_expiry: null,
  inspection_expiry: null,
  status: 'available',
  is_smart_vehicle: false,
  iot_device_id: ''
})

const rules = {
  plate_number: [
    { required: true, message: '请输入车牌号', trigger: 'blur' }
  ],
  vin: [
    { required: true, message: '请输入车架号', trigger: 'blur' },
    { min: 17, max: 17, message: '车架号必须为17位', trigger: 'blur' }
  ],
  brand: [
    { required: true, message: '请输入品牌', trigger: 'blur' }
  ],
  model: [
    { required: true, message: '请输入型号', trigger: 'blur' }
  ],
  year: [
    { required: true, message: '请选择出厂年份', trigger: 'change' }
  ],
  fuel_type: [
    { required: true, message: '请选择燃料类型', trigger: 'change' }
  ],
  transmission: [
    { required: true, message: '请选择变速箱类型', trigger: 'change' }
  ],
  registration_date: [
    { required: true, message: '请选择注册日期', trigger: 'change' }
  ],
  status: [
    { required: true, message: '请选择状态', trigger: 'change' }
  ]
}

const goBack = () => {
  router.push('/vehicles')
}

const handleFileChange = (file) => {
  const isJPG = file.raw.type === 'image/jpeg' || file.raw.type === 'image/png'
  const isLt2M = file.raw.size / 1024 / 1024 < 2
  
  if (!isJPG) {
    ElMessage.error('上传图片只能是 JPG 或 PNG 格式!')
    return
  }
  if (!isLt2M) {
    ElMessage.error('上传图片大小不能超过 2MB!')
    return
  }
  
  imageUrl.value = URL.createObjectURL(file.raw)
}

const fetchVehicleDetail = async () => {
  if (!isEdit.value) return
  
  try {
    const res = await getVehicleDetail(route.params.id)
    const data = res.data
    Object.assign(formData, {
      plate_number: data.plate_number,
      vin: data.vin,
      brand: data.brand,
      model: data.model,
      year: data.year ? String(data.year) : null,
      color: data.color,
      fuel_type: data.fuel_type,
      transmission: data.transmission,
      mileage: data.mileage,
      seating_capacity: data.seating_capacity,
      registration_date: data.registration_date,
      insurance_expiry: data.insurance_expiry,
      inspection_expiry: data.inspection_expiry,
      status: data.status,
      is_smart_vehicle: data.is_smart_vehicle,
      iot_device_id: data.iot_device_id
    })
  } catch (error) {
    ElMessage.error('获取车辆详情失败')
  }
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  
  loading.value = true
  
  try {
    const submitData = {
      ...formData,
      year: formData.year ? parseInt(formData.year) : null
    }
    
    if (isEdit.value) {
      await updateVehicle(route.params.id, submitData)
      ElMessage.success('编辑成功')
    } else {
      await createVehicle(submitData)
      ElMessage.success('添加成功')
    }
    
    router.push('/vehicles')
  } catch (error) {
    ElMessage.error(isEdit.value ? '编辑失败' : '添加失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchVehicleDetail()
})
</script>

<style lang="scss" scoped>
.vehicle-form-container {
  .form-card {
    max-width: 800px;
  }
  
  .vehicle-form {
    padding: 20px 0;
    
    .form-actions {
      padding-top: 20px;
      text-align: center;
    }
    
    .form-hint {
      margin-left: 10px;
      color: #909399;
      font-size: 12px;
    }
  }
  
  .avatar-uploader {
    :deep(.el-upload) {
      border: 1px dashed #d9d9d9;
      border-radius: 6px;
      cursor: pointer;
      position: relative;
      overflow: hidden;
      
      &:hover {
        border-color: #409EFF;
      }
    }
    
    .avatar-uploader-icon {
      font-size: 28px;
      color: #8c939d;
      width: 178px;
      height: 134px;
      line-height: 134px;
      text-align: center;
    }
    
    .avatar {
      width: 178px;
      height: 134px;
      display: block;
      object-fit: cover;
    }
  }
  
  .upload-tip {
    font-size: 12px;
    color: #909399;
    margin-top: 8px;
  }
}
</style>
