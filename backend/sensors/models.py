from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from vehicles.models import Vehicle

User = get_user_model()


class IotDevice(models.Model):
    DEVICE_TYPE_CHOICES = [
        ('obd', 'OBD-II诊断设备'),
        ('bms', '电池管理系统'),
        ('tpms', '胎压监测系统'),
        ('gps', 'GPS定位设备'),
        ('camera', '行车记录仪'),
        ('other', '其他设备'),
    ]
    
    STATUS_CHOICES = [
        ('active', '活跃'),
        ('inactive', '非活跃'),
        ('maintenance', '维护中'),
        ('faulty', '故障'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='iot_devices', verbose_name='车辆')
    device_id = models.CharField(max_length=100, unique=True, verbose_name='设备ID')
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPE_CHOICES, verbose_name='设备类型')
    manufacturer = models.CharField(max_length=100, null=True, blank=True, verbose_name='制造商')
    model = models.CharField(max_length=100, null=True, blank=True, verbose_name='型号')
    firmware_version = models.CharField(max_length=50, null=True, blank=True, verbose_name='固件版本')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', verbose_name='状态')
    last_heartbeat = models.DateTimeField(null=True, blank=True, verbose_name='最后心跳时间')
    installation_date = models.DateField(null=True, blank=True, verbose_name='安装日期')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'iot_devices'
        verbose_name = '物联网设备'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.get_device_type_display()} - {self.device_id}'


class SensorData(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='sensor_data', verbose_name='车辆')
    device = models.ForeignKey(IotDevice, on_delete=models.SET_NULL, null=True, blank=True, related_name='sensor_data', verbose_name='设备')
    timestamp = models.DateTimeField(default=timezone.now, verbose_name='时间戳')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    speed = models.FloatField(null=True, blank=True, verbose_name='车速(km/h)')
    rpm = models.IntegerField(null=True, blank=True, verbose_name='发动机转速')
    coolant_temp = models.FloatField(null=True, blank=True, verbose_name='冷却液温度(°C)')
    fuel_level = models.FloatField(null=True, blank=True, verbose_name='燃油液位(%)')
    battery_voltage = models.FloatField(null=True, blank=True, verbose_name='电池电压(V)')
    engine_load = models.FloatField(null=True, blank=True, verbose_name='发动机负荷(%)')
    throttle_position = models.FloatField(null=True, blank=True, verbose_name='节气门位置(%)')
    intake_air_temp = models.FloatField(null=True, blank=True, verbose_name='进气温度(°C)')
    mass_air_flow = models.FloatField(null=True, blank=True, verbose_name='空气流量(g/s)')
    ambient_temp = models.FloatField(null=True, blank=True, verbose_name='环境温度(°C)')
    barometric_pressure = models.FloatField(null=True, blank=True, verbose_name='大气压力(kPa)')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'sensor_data'
        verbose_name = '传感器数据'
        verbose_name_plural = verbose_name
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['vehicle', '-timestamp']),
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.timestamp}'


class TirePressure(models.Model):
    WHEEL_POSITION_CHOICES = [
        ('fl', '左前轮'),
        ('fr', '右前轮'),
        ('rl', '左后轮'),
        ('rr', '右后轮'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='tire_pressures', verbose_name='车辆')
    wheel_position = models.CharField(max_length=2, choices=WHEEL_POSITION_CHOICES, verbose_name='车轮位置')
    pressure = models.FloatField(verbose_name='胎压(bar)')
    temperature = models.FloatField(null=True, blank=True, verbose_name='胎温(°C)')
    is_normal = models.BooleanField(default=True, verbose_name='是否正常')
    warning_level = models.CharField(
        max_length=20, 
        default='normal',
        choices=[
            ('normal', '正常'),
            ('low', '低压警告'),
            ('high', '高压警告'),
            ('critical', '严重警告'),
        ],
        verbose_name='警告级别'
    )
    timestamp = models.DateTimeField(default=timezone.now, verbose_name='时间戳')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'tire_pressures'
        verbose_name = '胎压数据'
        verbose_name_plural = verbose_name
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['vehicle', 'wheel_position', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_wheel_position_display()}: {self.pressure}bar'


class BatteryStatus(models.Model):
    HEALTH_STATUS_CHOICES = [
        ('excellent', '优秀'),
        ('good', '良好'),
        ('fair', '一般'),
        ('poor', '差'),
        ('replace', '需要更换'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='battery_statuses', verbose_name='车辆')
    voltage = models.FloatField(verbose_name='电压(V)')
    current = models.FloatField(null=True, blank=True, verbose_name='电流(A)')
    state_of_charge = models.FloatField(verbose_name='电量(%)')
    state_of_health = models.FloatField(null=True, blank=True, verbose_name='健康度(%)')
    health_status = models.CharField(max_length=20, choices=HEALTH_STATUS_CHOICES, default='good', verbose_name='健康状态')
    temperature = models.FloatField(null=True, blank=True, verbose_name='温度(°C)')
    cycle_count = models.IntegerField(null=True, blank=True, verbose_name='循环次数')
    remaining_capacity = models.FloatField(null=True, blank=True, verbose_name='剩余容量(Ah)')
    full_capacity = models.FloatField(null=True, blank=True, verbose_name='满电容量(Ah)')
    is_charging = models.BooleanField(default=False, verbose_name='是否充电中')
    timestamp = models.DateTimeField(default=timezone.now, verbose_name='时间戳')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'battery_statuses'
        verbose_name = '电池状态'
        verbose_name_plural = verbose_name
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['vehicle', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.state_of_charge}%'


class DrivingBehavior(models.Model):
    BEHAVIOR_TYPE_CHOICES = [
        ('rapid_acceleration', '急加速'),
        ('rapid_deceleration', '急减速'),
        ('sharp_turn', '急转弯'),
        ('over_speed', '超速'),
        ('fatigue_driving', '疲劳驾驶'),
        ('idle_time_long', '长时间怠速'),
        ('other', '其他'),
    ]
    
    SEVERITY_CHOICES = [
        ('mild', '轻微'),
        ('moderate', '中等'),
        ('severe', '严重'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='driving_behaviors', verbose_name='车辆')
    driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='driving_behaviors', verbose_name='驾驶员')
    behavior_type = models.CharField(max_length=30, choices=BEHAVIOR_TYPE_CHOICES, verbose_name='行为类型')
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='mild', verbose_name='严重程度')
    timestamp = models.DateTimeField(default=timezone.now, verbose_name='时间戳')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    location = models.CharField(max_length=255, null=True, blank=True, verbose_name='位置')
    speed_at_time = models.FloatField(null=True, blank=True, verbose_name='当时车速')
    acceleration = models.FloatField(null=True, blank=True, verbose_name='加速度(m/s²)')
    impact_score = models.IntegerField(default=0, verbose_name='影响分数')
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'driving_behaviors'
        verbose_name = '驾驶行为记录'
        verbose_name_plural = verbose_name
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['vehicle', '-timestamp']),
            models.Index(fields=['driver', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_behavior_type_display()}'
