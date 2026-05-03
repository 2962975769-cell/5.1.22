from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class CommunityCategory(models.Model):
    name = models.CharField(max_length=50, verbose_name='分类名称')
    code = models.CharField(max_length=30, unique=True, verbose_name='分类代码')
    description = models.TextField(null=True, blank=True, verbose_name='描述')
    icon = models.CharField(max_length=100, null=True, blank=True, verbose_name='图标')
    color = models.CharField(max_length=20, default='#3B82F6', verbose_name='颜色')
    sort_order = models.IntegerField(default=0, verbose_name='排序')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'community_categories'
        verbose_name = '社区活动分类'
        verbose_name_plural = verbose_name
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class CommunityEvent(models.Model):
    EVENT_TYPE_CHOICES = [
        ('test_drive', '试驾聚会'),
        ('maintenance_training', '维修技能培训'),
        ('meetup', '车友聚会'),
        ('race', '赛车活动'),
        ('charity', '公益活动'),
        ('seminar', '技术讲座'),
        ('other', '其他活动'),
    ]
    
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
        ('registration_open', '报名中'),
        ('registration_closed', '报名截止'),
        ('ongoing', '进行中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]
    
    AUDIENCE_CHOICES = [
        ('all', '所有人'),
        ('verified', '实名认证用户'),
        ('premium', '高级会员'),
        ('invite_only', '仅邀请'),
    ]
    
    category = models.ForeignKey(CommunityCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='events', verbose_name='分类')
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events', verbose_name='组织者')
    
    title = models.CharField(max_length=200, verbose_name='活动标题')
    event_type = models.CharField(max_length=30, choices=EVENT_TYPE_CHOICES, default='meetup', verbose_name='活动类型')
    description = models.TextField(verbose_name='活动描述')
    rich_content = models.TextField(null=True, blank=True, verbose_name='富文本内容')
    
    cover_image = models.ImageField(upload_to='events/', null=True, blank=True, verbose_name='封面图片')
    banner_image = models.ImageField(upload_to='events/', null=True, blank=True, verbose_name='横幅图片')
    
    location = models.CharField(max_length=255, verbose_name='活动地点')
    latitude = models.FloatField(null=True, blank=True, verbose_name='纬度')
    longitude = models.FloatField(null=True, blank=True, verbose_name='经度')
    
    start_time = models.DateTimeField(verbose_name='开始时间')
    end_time = models.DateTimeField(verbose_name='结束时间')
    
    registration_start_time = models.DateTimeField(verbose_name='报名开始时间')
    registration_end_time = models.DateTimeField(verbose_name='报名截止时间')
    
    max_participants = models.IntegerField(default=100, verbose_name='最大参与人数')
    min_participants = models.IntegerField(default=1, verbose_name='最少参与人数')
    current_participants = models.IntegerField(default=0, verbose_name='当前参与人数')
    
    is_free = models.BooleanField(default=True, verbose_name='是否免费')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='价格')
    currency = models.CharField(max_length=10, default='CNY', verbose_name='货币')
    
    audience_type = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default='all', verbose_name='参与人群')
    min_credit_score = models.FloatField(default=0, verbose_name='最低信用分要求')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name='状态')
    is_featured = models.BooleanField(default=False, verbose_name='是否推荐')
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    
    contact_person = models.CharField(max_length=50, null=True, blank=True, verbose_name='联系人')
    contact_phone = models.CharField(max_length=20, null=True, blank=True, verbose_name='联系电话')
    contact_wechat = models.CharField(max_length=50, null=True, blank=True, verbose_name='微信号')
    
    tags = models.JSONField(null=True, blank=True, verbose_name='标签')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'community_events'
        verbose_name = '社区活动'
        verbose_name_plural = verbose_name
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['status', '-start_time']),
            models.Index(fields=['event_type', '-start_time']),
            models.Index(fields=['category', '-start_time']),
        ]

    def is_registration_open(self):
        now = timezone.now()
        return (self.registration_start_time <= now <= self.registration_end_time and
                self.status == 'registration_open' and
                self.current_participants < self.max_participants)

    def get_status_display_text(self):
        now = timezone.now()
        if self.status == 'cancelled':
            return '已取消'
        elif self.status == 'completed':
            return '已完成'
        elif now < self.registration_start_time:
            return '即将开始报名'
        elif self.is_registration_open():
            return '报名中'
        elif now > self.registration_end_time and now < self.start_time:
            return '报名已截止'
        elif self.start_time <= now <= self.end_time:
            return '进行中'
        else:
            return '已结束'

    def __str__(self):
        return f'{self.title} - {self.start_time.date()}'


class EventRegistration(models.Model):
    STATUS_CHOICES = [
        ('pending', '待确认'),
        ('confirmed', '已确认'),
        ('waiting_list', '候补'),
        ('cancelled', '已取消'),
        ('attended', '已出席'),
        ('no_show', '未出席'),
    ]
    
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name='registrations', verbose_name='活动')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations', verbose_name='用户')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    registration_time = models.DateTimeField(default=timezone.now, verbose_name='报名时间')
    
    guest_count = models.IntegerField(default=0, verbose_name='随行人数')
    total_people = models.IntegerField(default=1, verbose_name='总人数')
    
    notes = models.TextField(null=True, blank=True, verbose_name='备注')
    additional_info = models.JSONField(null=True, blank=True, verbose_name='附加信息')
    
    check_in_time = models.DateTimeField(null=True, blank=True, verbose_name='签到时间')
    is_checked_in = models.BooleanField(default=False, verbose_name='是否已签到')
    
    rating = models.FloatField(null=True, blank=True, verbose_name='评分')
    feedback = models.TextField(null=True, blank=True, verbose_name='评价')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'event_registrations'
        verbose_name = '活动报名'
        verbose_name_plural = verbose_name
        unique_together = ['event', 'user']
        ordering = ['-registration_time']
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['user', '-registration_time']),
        ]

    def save(self, *args, **kwargs):
        self.total_people = 1 + self.guest_count
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'


class EventComment(models.Model):
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name='comments', verbose_name='活动')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_comments', verbose_name='用户')
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='父评论')
    
    content = models.TextField(verbose_name='评论内容')
    images = models.JSONField(null=True, blank=True, verbose_name='图片列表')
    
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    reply_count = models.IntegerField(default=0, verbose_name='回复数')
    
    is_pinned = models.BooleanField(default=False, verbose_name='是否置顶')
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'event_comments'
        verbose_name = '活动评论'
        verbose_name_plural = verbose_name
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.content[:50]}'


class EventLike(models.Model):
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name='likes', verbose_name='活动')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='liked_events', verbose_name='用户')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'event_likes'
        verbose_name = '活动点赞'
        verbose_name_plural = verbose_name
        unique_together = ['event', 'user']

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'


class EventFavorite(models.Model):
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name='favorites', verbose_name='活动')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorite_events', verbose_name='用户')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'event_favorites'
        verbose_name = '活动收藏'
        verbose_name_plural = verbose_name
        unique_together = ['event', 'user']

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'


class CommunityPost(models.Model):
    POST_TYPE_CHOICES = [
        ('discussion', '讨论'),
        ('question', '提问'),
        ('sharing', '分享'),
        ('experience', '经验'),
        ('news', '资讯'),
        ('other', '其他'),
    ]
    
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
        ('hidden', '已隐藏'),
        ('removed', '已移除'),
    ]
    
    category = models.ForeignKey(CommunityCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='posts', verbose_name='分类')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='community_posts', verbose_name='作者')
    
    title = models.CharField(max_length=200, verbose_name='标题')
    post_type = models.CharField(max_length=20, choices=POST_TYPE_CHOICES, default='discussion', verbose_name='帖子类型')
    content = models.TextField(verbose_name='内容')
    rich_content = models.TextField(null=True, blank=True, verbose_name='富文本内容')
    
    cover_image = models.ImageField(upload_to='community/', null=True, blank=True, verbose_name='封面图片')
    images = models.JSONField(null=True, blank=True, verbose_name='图片列表')
    videos = models.JSONField(null=True, blank=True, verbose_name='视频列表')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published', verbose_name='状态')
    is_featured = models.BooleanField(default=False, verbose_name='是否推荐')
    is_edited = models.BooleanField(default=False, verbose_name='是否编辑过')
    
    view_count = models.IntegerField(default=0, verbose_name='浏览次数')
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    comment_count = models.IntegerField(default=0, verbose_name='评论数')
    share_count = models.IntegerField(default=0, verbose_name='分享数')
    
    tags = models.JSONField(null=True, blank=True, verbose_name='标签')
    
    last_comment_at = models.DateTimeField(null=True, blank=True, verbose_name='最后评论时间')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'community_posts'
        verbose_name = '社区帖子'
        verbose_name_plural = verbose_name
        ordering = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['post_type', '-created_at']),
        ]

    def __str__(self):
        return f'{self.title} - {self.author.username}'


class PostComment(models.Model):
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name='comments', verbose_name='帖子')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='post_comments', verbose_name='用户')
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='父评论')
    reply_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reply_comments', verbose_name='回复谁')
    
    content = models.TextField(verbose_name='评论内容')
    images = models.JSONField(null=True, blank=True, verbose_name='图片列表')
    
    like_count = models.IntegerField(default=0, verbose_name='点赞数')
    reply_count = models.IntegerField(default=0, verbose_name='回复数')
    
    is_deleted = models.BooleanField(default=False, verbose_name='是否删除')
    
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'post_comments'
        verbose_name = '帖子评论'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.content[:50]}'


class PostLike(models.Model):
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE, related_name='likes', verbose_name='帖子')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='liked_posts', verbose_name='用户')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        db_table = 'post_likes'
        verbose_name = '帖子点赞'
        verbose_name_plural = verbose_name
        unique_together = ['post', 'user']

    def __str__(self):
        return f'{self.user.username} - {self.post.title}'
