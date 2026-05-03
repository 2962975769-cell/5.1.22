from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from vehicles.models import Vehicle

User = get_user_model()


class EmergencyContact(models.Model):
    RELATIONSHIP_CHOICES = [
        ('parent', '父母'),
        ('spouse', '配偶'),
        ('sibling', '兄弟姐妹'),
        ('friend', '朋友'),
        ('colleague', '同事'),
        ('other', '其他'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='emergency_contacts', verbose_name='用户')
    name = models.CharField(max_length=50, verbose_name='联系人姓名')
    phone = models.CharField(max_length=20, verbose_name='联系电话')
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES, verbose_name='关系')
    is_primary = models.BooleanField(default=False, verbose_name='是否主要联系人')
    notify_on_emergency = models.BooleanField(default=True, verbose_name='紧急情况时通知')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'emergency_contacts'
        verbose_name = '紧急联系人'
        verbose_name_plural = verbose_name
        ordering = ['-is_primary', 'name']

    def __str__(self):
        return f'{self.name} ({self.get_relationship_display()}) - {self.phone}'


class EmergencyAlert(models.Model):
    ALERT_TYPE_CHOICES = [
        ('accident', '交通事故'),
        ('medical', '医疗紧急'),
        ('breakdown', '车辆故障'),
        ('security', '安全威胁'),
        ('other', '其他紧急情况'),
    ]
    
    SEVERITY_CHOICES = [
        ('critical', '严重'),
        ('high', '高'),
        ('medium', '中等'),
        ('low', '低'),
    ]
    
    STATUS_CHOICES = [
        ('triggered', '已触发'),
        ('acknowledged', '已确认'),
        ('dispatched', '已派单'),
        ('in_progress', '救援中'),
        ('resolved', '已解决'),
        ('cancelled', '已取消'),
        ('false_alarm', '误报'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='emergency_alerts', verbose_name='用户')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='emergency_alerts', verbose_name='车辆')
    
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES, default='other', verbose_name='警报类型')
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium', verbose_name='严重程度')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='triggered', verbose_name='状态')
    
    latitude = models.FloatField(verbose_name='纬度')
    longitude = models.FloatField(verbose_name='经度')
    location_address = models.CharField(max_length=255, null=True, blank=True, verbose_name='位置地址')
    location_name = models.CharField(max_length=100, null=True, blank=True, verbose_name='位置名称')
    
    description = models.TextField(null=True, blank=True, verbose_name='描述')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    
    is_manual_trigger = models.BooleanField(default=True, verbose_name='是否手动触发')
    auto_trigger_reason = models.CharField(max_length=100, null=True, blank=True, verbose_name='自动触发原因')
    
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='acknowledged_alerts', verbose_name='确认人')
    acknowledged_at = models.DateTimeField(null=True, blank=True, verbose_name='确认时间')
    
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='解决时间')
    resolution_notes = models.TextField(null=True, blank=True, verbose_name='解决说明')
    
    contacts_notified = models.BooleanField(default=False, verbose_name='联系人已通知')
    emergency_services_notified = models.BooleanField(default=False, verbose_name='紧急服务已通知')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'emergency_alerts'
        verbose_name = '紧急警报'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['severity', '-created_at']),
        ]

    def get_nearby_services(self):
        return {
            'police': {'distance': 2.5, 'phone': '110'},
            'hospital': {'distance': 3.2, 'phone': '120'},
            'fire': {'distance': 4.1, 'phone': '119'},
            'road_assistance': {'distance': 1.8, 'phone': '400-888-8888'},
        }

    def __str__(self):
        return f'警报 {self.id} - {self.get_alert_type_display()} - {self.get_status_display()}'


class RescueDispatch(models.Model):
    STATUS_CHOICES = [
        ('pending', '待派单'),
        ('dispatched', '已派单'),
        ('en_route', '途中'),
        ('on_site', '已到达现场'),
        ('in_progress', '救援中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]
    
    alert = models.ForeignKey(EmergencyAlert, on_delete=models.CASCADE, related_name='dispatches', verbose_name='警报')
    service_type = models.CharField(max_length=50, verbose_name='服务类型')
    service_provider = models.CharField(max_length=100, verbose_name='服务提供者')
    contact_phone = models.CharField(max_length=20, verbose_name='联系电话')
    
    dispatcher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='dispatched_rescues', verbose_name='调度员')
    assigned_team = models.CharField(max_length=100, null=True, blank=True, verbose_name='指派团队')
    team_contact = models.CharField(max_length=20, null=True, blank=True, verbose_name='团队联系方式')
    
    estimated_arrival_time = models.IntegerField(null=True, blank=True, verbose_name='预计到达时间(分钟)')
    actual_arrival_time = models.DateTimeField(null=True, blank=True, verbose_name='实际到达时间')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'rescue_dispatches'
        verbose_name = '救援调度'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'调度 {self.id} - {self.service_type} - {self.get_status_display()}'


class EmergencyLocationHistory(models.Model):
    alert = models.ForeignKey(EmergencyAlert, on_delete=models.CASCADE, related_name='location_history', verbose_name='警报')
    latitude = models.FloatField(verbose_name='纬度')
    longitude = models.FloatField(verbose_name='经度')
    location_address = models.CharField(max_length=255, null=True, blank=True, verbose_name='位置地址')
    accuracy = models.FloatField(null=True, blank=True, verbose_name='精度(米)')
    timestamp = models.DateTimeField(default=timezone.now, verbose_name='时间戳')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'emergency_location_history'
        verbose_name = '紧急位置历史'
        verbose_name_plural = verbose_name
        ordering = ['-timestamp']

    def __str__(self):
        return f'警报 {self.alert_id} - ({self.latitude}, {self.longitude}) @ {self.timestamp}'


class SOSButton(models.Model):
    device_id = models.CharField(max_length=100, unique=True, verbose_name='设备ID')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sos_buttons', verbose_name='关联用户')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='sos_buttons', verbose_name='关联车辆')
    
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    last_signal = models.DateTimeField(null=True, blank=True, verbose_name='最后信号时间')
    battery_level = models.FloatField(null=True, blank=True, verbose_name='电池电量')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'sos_buttons'
        verbose_name = 'SOS按钮'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'SOS {self.device_id}'
