from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from vehicles.models import Vehicle

User = get_user_model()


class ServiceType(models.Model):
    TYPE_CHOICES = [
        ('ride_hailing', '网约车'),
        ('carpool', '拼车'),
        ('chauffer', '代驾'),
        ('valet', '代泊车'),
        ('car_rental', '租车'),
        ('test_drive', '试驾'),
    ]
    
    name = models.CharField(max_length=50, verbose_name='服务名称')
    code = models.CharField(max_length=20, choices=TYPE_CHOICES, unique=True, verbose_name='服务代码')
    description = models.TextField(null=True, blank=True, verbose_name='描述')
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='基础价格')
    price_per_km = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='每公里价格')
    price_per_minute = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='每分钟价格')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    min_credit_score = models.FloatField(default=70.0, verbose_name='最低信用分要求')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'service_types'
        verbose_name = '服务类型'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} ({self.get_code_display()})'


class ServiceOrder(models.Model):
    STATUS_CHOICES = [
        ('pending', '待接单'),
        ('accepted', '已接单'),
        ('arrived', '已到达'),
        ('in_progress', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('rejected', '已拒绝'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('refunded', '已退款'),
        ('cancelled', '已取消'),
    ]
    
    service_type = models.ForeignKey(ServiceType, on_delete=models.PROTECT, related_name='orders', verbose_name='服务类型')
    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='customer_orders', verbose_name='客户')
    provider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='provider_orders', verbose_name='服务提供者')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='service_orders', verbose_name='车辆')
    
    start_location = models.CharField(max_length=255, verbose_name='出发地')
    start_latitude = models.FloatField(null=True, blank=True, verbose_name='出发纬度')
    start_longitude = models.FloatField(null=True, blank=True, verbose_name='出发经度')
    end_location = models.CharField(max_length=255, verbose_name='目的地')
    end_latitude = models.FloatField(null=True, blank=True, verbose_name='目的纬度')
    end_longitude = models.FloatField(null=True, blank=True, verbose_name='目的经度')
    
    scheduled_time = models.DateTimeField(null=True, blank=True, verbose_name='预约时间')
    actual_start_time = models.DateTimeField(null=True, blank=True, verbose_name='实际开始时间')
    actual_end_time = models.DateTimeField(null=True, blank=True, verbose_name='实际结束时间')
    
    estimated_distance = models.FloatField(null=True, blank=True, verbose_name='预计距离(公里)')
    actual_distance = models.FloatField(null=True, blank=True, verbose_name='实际距离(公里)')
    estimated_duration = models.IntegerField(null=True, blank=True, verbose_name='预计时长(分钟)')
    actual_duration = models.IntegerField(null=True, blank=True, verbose_name='实际时长(分钟)')
    
    estimated_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='预估价格')
    actual_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='实际价格')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending', verbose_name='支付状态')
    
    customer_rating = models.FloatField(null=True, blank=True, verbose_name='客户评价评分')
    customer_feedback = models.TextField(null=True, blank=True, verbose_name='客户评价内容')
    provider_rating = models.FloatField(null=True, blank=True, verbose_name='服务者评价评分')
    provider_feedback = models.TextField(null=True, blank=True, verbose_name='服务者评价内容')
    
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    cancel_reason = models.TextField(null=True, blank=True, verbose_name='取消原因')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'service_orders'
        verbose_name = '服务订单'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', '-created_at']),
            models.Index(fields=['provider', '-created_at']),
            models.Index(fields=['status', '-created_at']),
        ]

    def calculate_estimated_price(self):
        if not self.service_type or not self.estimated_distance:
            return None
        
        price = self.service_type.base_price
        if self.estimated_distance:
            price += self.estimated_distance * float(self.service_type.price_per_km)
        if self.estimated_duration:
            price += self.estimated_duration * float(self.service_type.price_per_minute)
        
        self.estimated_price = round(price, 2)
        return self.estimated_price

    def save(self, *args, **kwargs):
        if self.estimated_price is None and self.estimated_distance:
            self.calculate_estimated_price()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'订单 {self.id} - {self.customer.username} - {self.get_status_display()}'


class ServiceMatch(models.Model):
    MATCH_STATUS_CHOICES = [
        ('matched', '已匹配'),
        ('accepted', '已接受'),
        ('rejected', '已拒绝'),
        ('expired', '已过期'),
    ]
    
    order = models.ForeignKey(ServiceOrder, on_delete=models.CASCADE, related_name='matches', verbose_name='订单')
    provider = models.ForeignKey(User, on_delete=models.CASCADE, related_name='matches', verbose_name='服务提供者')
    
    match_score = models.FloatField(verbose_name='匹配分数')
    distance_from_order = models.FloatField(null=True, blank=True, verbose_name='距订单位置(公里)')
    estimated_arrival_time = models.IntegerField(null=True, blank=True, verbose_name='预计到达时间(分钟)')
    
    status = models.CharField(max_length=20, choices=MATCH_STATUS_CHOICES, default='matched', verbose_name='状态')
    expires_at = models.DateTimeField(verbose_name='过期时间')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'service_matches'
        verbose_name = '服务匹配'
        verbose_name_plural = verbose_name
        ordering = ['-match_score']

    def __str__(self):
        return f'匹配 {self.id} - 订单 {self.order_id} - {self.provider.username}'


class ProviderAvailability(models.Model):
    STATUS_CHOICES = [
        ('available', '可用'),
        ('busy', '繁忙'),
        ('offline', '离线'),
        ('break', '休息中'),
    ]
    
    provider = models.OneToOneField(User, on_delete=models.CASCADE, related_name='availability', verbose_name='服务提供者')
    current_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='offline', verbose_name='当前状态')
    service_types = models.ManyToManyField(ServiceType, related_name='providers', verbose_name='可提供的服务类型')
    
    current_latitude = models.FloatField(null=True, blank=True, verbose_name='当前纬度')
    current_longitude = models.FloatField(null=True, blank=True, verbose_name='当前经度')
    current_address = models.CharField(max_length=255, null=True, blank=True, verbose_name='当前地址')
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='providers', verbose_name='服务车辆')
    
    total_orders = models.IntegerField(default=0, verbose_name='总订单数')
    completed_orders = models.IntegerField(default=0, verbose_name='完成订单数')
    cancelled_orders = models.IntegerField(default=0, verbose_name='取消订单数')
    average_rating = models.FloatField(default=5.0, verbose_name='平均评分')
    
    last_online = models.DateTimeField(null=True, blank=True, verbose_name='最后上线时间')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'provider_availability'
        verbose_name = '服务提供者可用性'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.provider.username} - {self.get_current_status_display()}'
