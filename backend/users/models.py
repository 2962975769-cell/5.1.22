from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    USER_TYPE_CHOICES = [
        ('owner', '车主'),
        ('driver', '代驾司机'),
        ('service', '服务商'),
        ('admin', '管理员'),
    ]
    
    phone = models.CharField(max_length=20, unique=True, verbose_name='手机号')
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='owner', verbose_name='用户类型')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='头像')
    real_name = models.CharField(max_length=50, null=True, blank=True, verbose_name='真实姓名')
    id_card = models.CharField(max_length=18, null=True, blank=True, verbose_name='身份证号')
    is_verified = models.BooleanField(default=False, verbose_name='是否实名认证')
    credit_score = models.FloatField(default=100.0, verbose_name='信用分')
    total_ratings = models.IntegerField(default=0, verbose_name='总评价数')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='注册时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    def update_credit_score(self, rating):
        if 0 <= rating <= 5:
            self.total_ratings += 1
            weight = min(1.0, self.total_ratings / 100)
            score_change = (rating - 3) * 2
            self.credit_score = (
                self.credit_score * (1 - weight * 0.1) + 
                (self.credit_score + score_change) * weight * 0.1
            )
            self.credit_score = max(0.0, min(100.0, self.credit_score))
            self.save()
            CreditHistory.objects.create(
                user=self,
                rating=rating,
                score_change=score_change,
                new_score=self.credit_score
            )

    def __str__(self):
        return self.username


class CreditHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='credit_history', verbose_name='用户')
    rating = models.FloatField(verbose_name='评分')
    score_change = models.FloatField(verbose_name='分数变化')
    new_score = models.FloatField(verbose_name='新分数')
    description = models.TextField(null=True, blank=True, verbose_name='描述')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='时间')

    class Meta:
        db_table = 'credit_history'
        verbose_name = '信用历史'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.new_score:.1f}'


class DriverProfile(models.Model):
    STATUS_CHOICES = [
        ('available', '空闲'),
        ('busy', '服务中'),
        ('offline', '离线'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile', verbose_name='用户')
    license_number = models.CharField(max_length=20, unique=True, verbose_name='驾驶证号')
    license_issue_date = models.DateField(verbose_name='领证日期')
    license_expiry_date = models.DateField(verbose_name='有效期至')
    driving_experience_years = models.IntegerField(default=0, verbose_name='驾龄')
    current_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='offline', verbose_name='当前状态')
    current_location = models.CharField(max_length=255, null=True, blank=True, verbose_name='当前位置')
    current_latitude = models.FloatField(null=True, blank=True, verbose_name='当前纬度')
    current_longitude = models.FloatField(null=True, blank=True, verbose_name='当前经度')
    total_trips = models.IntegerField(default=0, verbose_name='总接单量')
    completed_trips = models.IntegerField(default=0, verbose_name='完成订单量')
    average_rating = models.FloatField(default=5.0, verbose_name='平均评分')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'driver_profiles'
        verbose_name = '代驾司机档案'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.user.real_name or self.user.username} - 代驾司机'
