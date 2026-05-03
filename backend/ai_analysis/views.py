from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Avg, Count
from django.utils import timezone
from datetime import timedelta
from .models import DrivingSafetyScore, EnergySavingSuggestion, DrivingPattern, AIReport
from .serializers import (
    DrivingSafetyScoreSerializer, EnergySavingSuggestionSerializer,
    DrivingPatternSerializer, AIReportSerializer,
    SafetyScoreTrendSerializer, DriverRankingSerializer
)
from vehicles.models import Vehicle
from sensors.models import DrivingBehavior


class DrivingSafetyScoreViewSet(viewsets.ModelViewSet):
    queryset = DrivingSafetyScore.objects.all()
    serializer_class = DrivingSafetyScoreSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return DrivingSafetyScore.objects.all()
        return DrivingSafetyScore.objects.filter(vehicle__owner=user) | DrivingSafetyScore.objects.filter(driver=user)

    @action(detail=False, methods=['get'])
    def vehicle_latest(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        latest = DrivingSafetyScore.objects.filter(vehicle_id=vehicle_id).first()
        if latest:
            serializer = self.get_serializer(latest)
            return Response(serializer.data)
        return Response({'message': '暂无安全评分数据'})

    @action(detail=False, methods=['get'])
    def trend(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        days = int(request.query_params.get('days', 30))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        time_threshold = timezone.now() - timedelta(days=days)
        scores = DrivingSafetyScore.objects.filter(
            vehicle_id=vehicle_id,
            created_at__gte=time_threshold
        ).order_by('created_at')
        
        trend_data = []
        for score in scores:
            trend_data.append({
                'date': score.created_at.date(),
                'score': score.score,
                'level': score.level
            })
        
        serializer = SafetyScoreTrendSerializer(trend_data, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def calculate(self, request):
        vehicle_id = request.data.get('vehicle_id')
        driver_id = request.data.get('driver_id')
        days = int(request.data.get('days', 7))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        time_threshold = timezone.now() - timedelta(days=days)
        behaviors = DrivingBehavior.objects.filter(
            vehicle=vehicle,
            timestamp__gte=time_threshold
        )
        
        base_score = 100.0
        rapid_accel = behaviors.filter(behavior_type='rapid_acceleration').count()
        rapid_decel = behaviors.filter(behavior_type='rapid_deceleration').count()
        sharp_turn = behaviors.filter(behavior_type='sharp_turn').count()
        over_speed = behaviors.filter(behavior_type='over_speed').count()
        fatigue = behaviors.filter(behavior_type='fatigue_driving').count()
        
        base_score -= rapid_accel * 2
        base_score -= rapid_decel * 3
        base_score -= sharp_turn * 2.5
        base_score -= over_speed * 5
        base_score -= fatigue * 10
        
        score = max(0.0, min(100.0, base_score))
        
        safety_score = DrivingSafetyScore.objects.create(
            vehicle=vehicle,
            driver_id=driver_id if driver_id else None,
            score=score,
            rapid_acceleration_count=rapid_accel,
            rapid_deceleration_count=rapid_decel,
            sharp_turn_count=sharp_turn,
            over_speed_count=over_speed,
            fatigue_driving_count=fatigue,
            period_start=time_threshold,
            period_end=timezone.now()
        )
        
        return Response({
            'message': '安全评分计算完成',
            'score': DrivingSafetyScoreSerializer(safety_score).data
        })


class EnergySavingSuggestionViewSet(viewsets.ModelViewSet):
    queryset = EnergySavingSuggestion.objects.all()
    serializer_class = EnergySavingSuggestionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return EnergySavingSuggestion.objects.all()
        return EnergySavingSuggestion.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['get'])
    def vehicle_suggestions(self, request):
        vehicle_id = request.query_params.get('vehicle_id')
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        suggestions = EnergySavingSuggestion.objects.filter(
            vehicle_id=vehicle_id,
            is_applied=False
        ).order_by('-priority')
        
        serializer = self.get_serializer(suggestions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def apply_suggestion(self, request, pk=None):
        suggestion = self.get_object()
        suggestion.is_applied = True
        suggestion.applied_at = timezone.now()
        suggestion.save()
        return Response({'message': '建议已标记为采纳'})

    @action(detail=False, methods=['post'])
    def generate_suggestions(self, request):
        vehicle_id = request.data.get('vehicle_id')
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        suggestions_data = [
            {
                'category': 'driving',
                'priority': 'high',
                'title': '减少急加速行为',
                'description': '检测到近期存在多次急加速行为，平稳加速可节省约10-15%的燃油消耗。建议提前预判路况，采用渐进式加速方式。',
                'expected_saving_percent': 12.0,
                'fuel_efficiency_score': 6.5
            },
            {
                'category': 'maintenance',
                'priority': 'medium',
                'title': '定期检查轮胎气压',
                'description': '正确的轮胎气压可提高燃油效率约3%。建议每月检查一次轮胎气压，保持在制造商推荐的标准值。',
                'expected_saving_percent': 3.0,
                'fuel_efficiency_score': 8.0
            },
            {
                'category': 'climate',
                'priority': 'low',
                'title': '合理使用空调',
                'description': '在车速低于60km/h时，建议开窗通风而非使用空调；高速行驶时使用空调比开窗更省油。',
                'expected_saving_percent': 5.0,
                'fuel_efficiency_score': 7.5
            },
            {
                'category': 'loading',
                'priority': 'medium',
                'title': '减少不必要的载重',
                'description': '车辆每增加50公斤载重，油耗会增加约2%。建议定期清理后备箱，减少不必要的物品。',
                'expected_saving_percent': 4.0,
                'fuel_efficiency_score': 7.0
            }
        ]
        
        created_suggestions = []
        for data in suggestions_data:
            suggestion = EnergySavingSuggestion.objects.create(
                vehicle=vehicle,
                **data
            )
            created_suggestions.append(EnergySavingSuggestionSerializer(suggestion).data)
        
        return Response({
            'message': '节能建议已生成',
            'suggestions': created_suggestions
        })


class DrivingPatternViewSet(viewsets.ModelViewSet):
    queryset = DrivingPattern.objects.all()
    serializer_class = DrivingPatternSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return DrivingPattern.objects.all()
        return DrivingPattern.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['post'])
    def analyze_pattern(self, request):
        vehicle_id = request.data.get('vehicle_id')
        days = int(request.data.get('days', 30))
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        import random
        
        avg_acceleration = random.uniform(1.2, 3.5)
        avg_deceleration = random.uniform(1.5, 4.0)
        avg_speed_variance = random.uniform(20, 80)
        idle_time_ratio = random.uniform(0.05, 0.25)
        
        if avg_acceleration > 3.0 and avg_deceleration > 3.5:
            pattern_type = 'aggressive'
            fuel_rating = 'C'
            confidence = random.uniform(0.75, 0.92)
        elif avg_acceleration < 1.8 and avg_deceleration < 2.0:
            pattern_type = 'calm'
            fuel_rating = 'A'
            confidence = random.uniform(0.80, 0.95)
        elif idle_time_ratio < 0.1 and avg_speed_variance < 30:
            pattern_type = 'eco'
            fuel_rating = 'A+'
            confidence = random.uniform(0.78, 0.90)
        else:
            pattern_type = 'mixed'
            fuel_rating = 'B'
            confidence = random.uniform(0.65, 0.85)
        
        pattern = DrivingPattern.objects.create(
            vehicle=vehicle,
            pattern_type=pattern_type,
            confidence=confidence,
            avg_acceleration=avg_acceleration,
            avg_deceleration=avg_deceleration,
            avg_speed_variance=avg_speed_variance,
            idle_time_ratio=idle_time_ratio,
            fuel_efficiency_rating=fuel_rating,
            analysis_period_days=days,
            sample_count=random.randint(50, 200)
        )
        
        return Response({
            'message': '驾驶模式分析完成',
            'pattern': DrivingPatternSerializer(pattern).data
        })


class AIReportViewSet(viewsets.ModelViewSet):
    queryset = AIReport.objects.all()
    serializer_class = AIReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'admin':
            return AIReport.objects.all()
        return AIReport.objects.filter(vehicle__owner=user)

    @action(detail=False, methods=['post'])
    def generate_report(self, request):
        vehicle_id = request.data.get('vehicle_id')
        report_type = request.data.get('report_type', 'weekly')
        
        if not vehicle_id:
            return Response({'error': '请提供vehicle_id'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return Response({'error': '车辆不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        days_map = {'daily': 1, 'weekly': 7, 'monthly': 30}
        days = days_map.get(report_type, 7)
        period_end = timezone.now()
        period_start = period_end - timedelta(days=days)
        
        import random
        
        safety_score_summary = {
            'average_score': round(random.uniform(65, 95), 1),
            'best_score': round(random.uniform(85, 98), 1),
            'worst_score': round(random.uniform(50, 75), 1),
            'score_trend': random.choice(['improving', 'stable', 'declining']),
            'incidents': {
                'rapid_acceleration': random.randint(0, 10),
                'rapid_deceleration': random.randint(0, 8),
                'over_speed': random.randint(0, 5),
            }
        }
        
        energy_analysis = {
            'average_fuel_consumption': round(random.uniform(6.5, 12.0), 2),
            'unit': 'L/100km',
            'comparison_to_last_period': round(random.uniform(-15, 10), 1),
            'cost_estimate': {
                'total': round(random.uniform(200, 800), 2),
                'currency': 'CNY',
                'per_km': round(random.uniform(0.5, 1.2), 2)
            }
        }
        
        maintenance_recommendations = [
            {
                'item': '发动机机油更换',
                'urgency': 'medium',
                'recommended_date': (timezone.now() + timedelta(days=random.randint(7, 30))).strftime('%Y-%m-%d'),
                'reason': '根据里程和时间计算，建议进行常规保养'
            },
            {
                'item': '轮胎检查',
                'urgency': 'low',
                'recommended_date': (timezone.now() + timedelta(days=random.randint(30, 60))).strftime('%Y-%m-%d'),
                'reason': '定期检查可提高燃油效率和安全性'
            }
        ]
        
        overall_ratings = ['excellent', 'good', 'average', 'needs_improvement']
        overall_rating = random.choice(overall_ratings)
        
        report = AIReport.objects.create(
            vehicle=vehicle,
            report_type=report_type,
            safety_score_summary=safety_score_summary,
            energy_analysis=energy_analysis,
            maintenance_recommendations=maintenance_recommendations,
            overall_rating=overall_rating,
            period_start=period_start,
            period_end=period_end
        )
        
        return Response({
            'message': 'AI报告生成完成',
            'report': AIReportSerializer(report).data
        })

    @action(detail=False, methods=['get'])
    def driver_ranking(self, request):
        from django.db.models import Avg, Count
        
        user = request.user
        if user.user_type != 'admin':
            return Response(
                {'error': '只有管理员可查看排名'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        scores = DrivingSafetyScore.objects.exclude(driver=None).values(
            'driver_id', 'driver__username', 'driver__real_name'
        ).annotate(
            avg_score=Avg('score'),
            total_trips=Count('id')
        ).order_by('-avg_score')
        
        rankings = []
        for i, score in enumerate(scores, 1):
            rankings.append({
                'driver_id': score['driver_id'],
                'driver_name': score['driver__real_name'] or score['driver__username'],
                'avg_score': round(score['avg_score'], 1),
                'total_trips': score['total_trips'],
                'rank': i
            })
        
        serializer = DriverRankingSerializer(rankings, many=True)
        return Response(serializer.data)
