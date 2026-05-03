from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from vehicles.models import Vehicle

User = get_user_model()


class DrivingSafetyScore(models.Model):
    LEVEL_CHOICES = [
        ('excellent', '优秀'),
        ('good', '良好'),
        ('average', '一般'),
        ('poor', '较差'),
        ('dangerous', '危险'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='safety_scores', verbose_name='车辆')
    driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='safety_scores', verbose_name='驾驶员')
    score = models.FloatField(verbose_name='安全评分')
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, verbose_name='等级')
    
    rapid_acceleration_count = models.IntegerField(default=0, verbose_name='急加速次数')
    rapid_deceleration_count = models.IntegerField(default=0, verbose_name='急减速次数')
    sharp_turn_count = models.IntegerField(default=0, verbose_name='急转弯次数')
    over_speed_count = models.IntegerField(default=0, verbose_name='超速次数')
    fatigue_driving_count = models.IntegerField(default=0, verbose_name='疲劳驾驶次数')
    
    average_speed = models.FloatField(null=True, blank=True, verbose_name='平均速度')
    max_speed = models.FloatField(null=True, blank=True, verbose_name='最高速度')
    total_distance = models.FloatField(null=True, blank=True, verbose_name='总里程')
    driving_duration = models.IntegerField(null=True, blank=True, verbose_name='驾驶时长(分钟)')
    
    period_start = models.DateTimeField(verbose_name='统计开始时间')
    period_end = models.DateTimeField(verbose_name='统计结束时间')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'driving_safety_scores'
        verbose_name = '驾驶安全评分'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['vehicle', '-created_at']),
            models.Index(fields=['driver', '-created_at']),
        ]

    def calculate_level(self):
        if self.score >= 90:
            return 'excellent'
        elif self.score >= 75:
            return 'good'
        elif self.score >= 60:
            return 'average'
        elif self.score >= 40:
            return 'poor'
        else:
            return 'dangerous'

    def save(self, *args, **kwargs):
        self.level = self.calculate_level()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.score:.1f}分 ({self.get_level_display()})'


class EnergySavingSuggestion(models.Model):
    CATEGORY_CHOICES = [
        ('driving', '驾驶习惯'),
        ('maintenance', '车辆维护'),
        ('route', '路线规划'),
        ('climate', '空调使用'),
        ('loading', '载重优化'),
    ]
    
    PRIORITY_CHOICES = [
        ('high', '高优先级'),
        ('medium', '中优先级'),
        ('low', '低优先级'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='energy_suggestions', verbose_name='车辆')
    driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='energy_suggestions', verbose_name='驾驶员')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='类别')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium', verbose_name='优先级')
    title = models.CharField(max_length=200, verbose_name='标题')
    description = models.TextField(verbose_name='详细描述')
    expected_saving_percent = models.FloatField(null=True, blank=True, verbose_name='预期节能百分比')
    fuel_efficiency_score = models.FloatField(null=True, blank=True, verbose_name='燃油效率评分')
    
    related_data = models.JSONField(null=True, blank=True, verbose_name='相关数据')
    is_applied = models.BooleanField(default=False, verbose_name='是否已采纳')
    applied_at = models.DateTimeField(null=True, blank=True, verbose_name='采纳时间')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'energy_saving_suggestions'
        verbose_name = '节能建议'
        verbose_name_plural = verbose_name
        ordering = ['-priority', '-created_at']

    def __str__(self):
        return f'{self.title} - {self.get_priority_display()}'


class DrivingPattern(models.Model):
    PATTERN_TYPE_CHOICES = [
        ('aggressive', '激进型'),
        ('calm', '平稳型'),
        ('eco', '经济型'),
        ('mixed', '混合型'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='driving_patterns', verbose_name='车辆')
    driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='driving_patterns', verbose_name='驾驶员')
    pattern_type = models.CharField(max_length=20, choices=PATTERN_TYPE_CHOICES, verbose_name='驾驶模式类型')
    confidence = models.FloatField(verbose_name='置信度')
    
    avg_acceleration = models.FloatField(null=True, blank=True, verbose_name='平均加速度')
    avg_deceleration = models.FloatField(null=True, blank=True, verbose_name='平均减速度')
    avg_speed_variance = models.FloatField(null=True, blank=True, verbose_name='速度方差')
    idle_time_ratio = models.FloatField(null=True, blank=True, verbose_name='怠速时间占比')
    
    fuel_efficiency_rating = models.CharField(
        max_length=10,
        choices=[
            ('A+', '最优'),
            ('A', '优秀'),
            ('B', '良好'),
            ('C', '一般'),
            ('D', '较差'),
        ],
        null=True, blank=True,
        verbose_name='燃油效率等级'
    )
    
    analysis_period_days = models.IntegerField(default=30, verbose_name='分析周期(天)')
    sample_count = models.IntegerField(verbose_name='样本数量')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'driving_patterns'
        verbose_name = '驾驶模式分析'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_pattern_type_display()}'


class AIReport(models.Model):
    REPORT_TYPE_CHOICES = [
        ('daily', '日报'),
        ('weekly', '周报'),
        ('monthly', '月报'),
        ('custom', '自定义'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='ai_reports', verbose_name='车辆')
    driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_reports', verbose_name='驾驶员')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES, verbose_name='报告类型')
    
    safety_score_summary = models.JSONField(null=True, blank=True, verbose_name='安全评分摘要')
    energy_analysis = models.JSONField(null=True, blank=True, verbose_name='能耗分析')
    maintenance_recommendations = models.JSONField(null=True, blank=True, verbose_name='维护建议')
    driving_pattern_summary = models.JSONField(null=True, blank=True, verbose_name='驾驶模式摘要')
    
    overall_rating = models.CharField(
        max_length=10,
        choices=[
            ('excellent', '优秀'),
            ('good', '良好'),
            ('average', '一般'),
            ('needs_improvement', '需要改进'),
        ],
        null=True, blank=True,
        verbose_name='总体评级'
    )
    
    period_start = models.DateTimeField(verbose_name='统计开始时间')
    period_end = models.DateTimeField(verbose_name='统计结束时间')
    generated_at = models.DateTimeField(default=timezone.now, verbose_name='生成时间')

    class Meta:
        db_table = 'ai_reports'
        verbose_name = 'AI分析报告'
        verbose_name_plural = verbose_name
        ordering = ['-generated_at']

    def __str__(self):
        return f'{self.vehicle.plate_number} - {self.get_report_type_display()} ({self.generated_at.date()})'
