from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class Vehicle(models.Model):
    FUEL_TYPE_CHOICES = [
        ('gasoline', '汽油'),
        ('diesel', '柴油'),
        ('electric', '纯电动'),
        ('hybrid', '混合动力'),
        ('hydrogen', '氢能源'),
    ]
    
    TRANSMISSION_CHOICES = [
        ('manual', '手动挡'),
        ('automatic', '自动挡'),
    ]
    
    STATUS_CHOICES = [
        ('available', '可用'),
        ('in_use', '使用中'),
        ('maintenance', '维护中'),
        ('unavailable', '不可用'),
    ]
    
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vehicles', verbose_name='车主')
    plate_number = models.CharField(max_length=20, unique=True, verbose_name='车牌号')
    vin = models.CharField(max_length=17, unique=True, verbose_name='车架号(VIN)')
    brand = models.CharField(max_length=50, verbose_name='品牌')
    model = models.CharField(max_length=100, verbose_name='型号')
    year = models.IntegerField(verbose_name='出厂年份')
    color = models.CharField(max_length=30, null=True, blank=True, verbose_name='颜色')
    fuel_type = models.CharField(max_length=20, choices=FUEL_TYPE_CHOICES, verbose_name='燃料类型')
    transmission = models.CharField(max_length=20, choices=TRANSMISSION_CHOICES, verbose_name='变速箱')
    mileage = models.FloatField(default=0, verbose_name='里程数(公里)')
    seating_capacity = models.IntegerField(default=5, verbose_name='座位数')
    vehicle_photo = models.ImageField(upload_to='vehicles/', null=True, blank=True, verbose_name='车辆照片')
    registration_date = models.DateField(verbose_name='注册日期')
    insurance_expiry = models.DateField(null=True, blank=True, verbose_name='保险到期日')
    inspection_expiry = models.DateField(null=True, blank=True, verbose_name='年检到期日')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name='状态')
    is_smart_vehicle = models.BooleanField(default=False, verbose_name='是否智能车辆')
    iot_device_id = models.CharField(max_length=100, null=True, blank=True, verbose_name='物联网设备ID')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'vehicles'
        verbose_name = '车辆档案'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.brand} {self.model} - {self.plate_number}'


class MaintenanceRecord(models.Model):
    MAINTENANCE_TYPE_CHOICES = [
        ('routine', '常规保养'),
        ('repair', '维修'),
        ('inspection', '检测'),
        ('replacement', '部件更换'),
        ('other', '其他'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='maintenance_records', verbose_name='车辆')
    maintenance_type = models.CharField(max_length=20, choices=MAINTENANCE_TYPE_CHOICES, verbose_name='维护类型')
    service_provider = models.CharField(max_length=100, verbose_name='服务商')
    service_date = models.DateField(verbose_name='服务日期')
    mileage_at_service = models.FloatField(verbose_name='服务时里程')
    description = models.TextField(verbose_name='维护描述')
    cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='费用')
    next_service_date = models.DateField(null=True, blank=True, verbose_name='下次服务日期')
    next_service_mileage = models.FloatField(null=True, blank=True, verbose_name='下次服务里程')
    invoice_photo = models.ImageField(upload_to='maintenance/', null=True, blank=True, verbose_name='发票照片')
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'maintenance_records'
        verbose_name = '维护记录'
        verbose_name_plural = verbose_name
        ordering = ['-service_date']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_maintenance_type_display()}'


class VehicleSharing(models.Model):
    SHARING_TYPE_CHOICES = [
        ('carpool', '拼车'),
        ('rental', '出租'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('in_progress', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='sharings', verbose_name='车辆')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shared_vehicles', verbose_name='车主')
    sharer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='borrowed_vehicles', verbose_name='共享用户')
    sharing_type = models.CharField(max_length=20, choices=SHARING_TYPE_CHOICES, verbose_name='共享类型')
    start_location = models.CharField(max_length=255, verbose_name='出发地')
    end_location = models.CharField(max_length=255, verbose_name='目的地')
    start_latitude = models.FloatField(null=True, blank=True, verbose_name='出发纬度')
    start_longitude = models.FloatField(null=True, blank=True, verbose_name='出发经度')
    end_latitude = models.FloatField(null=True, blank=True, verbose_name='目的纬度')
    end_longitude = models.FloatField(null=True, blank=True, verbose_name='目的经度')
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    estimated_distance = models.FloatField(null=True, blank=True, verbose_name='预计距离(公里)')
    estimated_duration = models.IntegerField(null=True, blank=True, verbose_name='预计时长(分钟)')
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='价格')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    rating = models.FloatField(null=True, blank=True, verbose_name='评分')
    feedback = models.TextField(null=True, blank=True, verbose_name='评价')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'vehicle_sharings'
        verbose_name = '车辆共享'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_sharing_type_display()}'
