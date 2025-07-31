from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, date
from drf_spectacular.utils import extend_schema, OpenApiParameter

from monitoring.models import Campaign, Billboard
from monitoring.serializers_all.campaign import (
    CampaignSerializer, CampaignListSerializer, CampaignCreateSerializer,
    CampaignUpdateSerializer, CampaignPartialUpdateSerializer, CampaignFilterSerializer,
    CampaignAddBillboardSerializer, CampaignRemoveBillboardSerializer
)
from shared.pagination import CustomPageNumberPagination


class CampaignViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Campaign CRUD operations with filtering and search
    """
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'monthly_visit', 'is_active'
    ]
    search_fields = ['name', 'description']
    ordering_fields = [
        'name', 'start_date', 'end_date', 'monthly_visit', 'created_at', 'updated_at'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer class based on action"""
        if self.action == 'list':
            return CampaignListSerializer
        elif self.action == 'create':
            return CampaignCreateSerializer
        elif self.action == 'update':
            return CampaignUpdateSerializer
        elif self.action == 'partial_update':
            return CampaignPartialUpdateSerializer
        elif self.action == 'add_billboard':
            return CampaignAddBillboardSerializer
        elif self.action == 'remove_billboard':
            return CampaignRemoveBillboardSerializer
        return CampaignSerializer

    def get_queryset(self):
        """Custom queryset with filtering and user-based access control"""
        # Start with base queryset
        queryset = Campaign.objects.select_related('user', 'created_by', 'last_updated_by').prefetch_related('billboards')
        
        # Apply user-based filtering
        user = self.request.user
        if user.is_authenticated:
            # Check if user is admin (superuser or staff)
            if user.is_superuser or user.is_staff:
                # Admin can see all campaigns
                pass
            else:
                # Regular users can only see their own campaigns
                queryset = queryset.filter(user=user)
        
        # Apply custom filters
        filter_serializer = CampaignFilterSerializer(data=self.request.query_params)
        if filter_serializer.is_valid():
            filters = filter_serializer.validated_data
            
            # Name filter (case-insensitive)
            if filters.get('name'):
                queryset = queryset.filter(name__icontains=filters['name'])
            
            # Status filter
            if filters.get('status'):
                status_filter = filters['status']
                today = timezone.now().date()
                
                if status_filter == 'active':
                    queryset = queryset.filter(start_date__lte=today, end_date__gte=today)
                elif status_filter == 'upcoming':
                    queryset = queryset.filter(start_date__gt=today)
                elif status_filter == 'completed':
                    queryset = queryset.filter(end_date__lt=today)
            
            # Monthly visit filter
            if filters.get('monthly_visit'):
                queryset = queryset.filter(monthly_visit=filters['monthly_visit'])
            
            # Active status filter
            if filters.get('is_active') is not None:
                queryset = queryset.filter(is_active=filters['is_active'])
            
            # Date range filters
            if filters.get('start_date_after'):
                queryset = queryset.filter(start_date__gte=filters['start_date_after'])
            if filters.get('start_date_before'):
                queryset = queryset.filter(start_date__lte=filters['start_date_before'])
            if filters.get('end_date_after'):
                queryset = queryset.filter(end_date__gte=filters['end_date_after'])
            if filters.get('end_date_before'):
                queryset = queryset.filter(end_date__lte=filters['end_date_before'])
            if filters.get('created_after'):
                queryset = queryset.filter(created_at__gte=filters['created_after'])
            if filters.get('created_before'):
                queryset = queryset.filter(created_at__lte=filters['created_before'])
            
            # Has billboards filter
            if filters.get('has_billboards') is not None:
                if filters['has_billboards']:
                    queryset = queryset.filter(billboards__isnull=False).distinct()
                else:
                    queryset = queryset.filter(billboards__isnull=True)
        
        return queryset

    def perform_create(self, serializer):
        """Custom create method with user tracking"""
        serializer.save(
            user=self.request.user,
            created_by=self.request.user,
            last_updated_by=self.request.user
        )

    def perform_update(self, serializer):
        """Custom update method with user tracking"""
        serializer.save(last_updated_by=self.request.user)

    @extend_schema(
        summary="Get active campaigns",
        description="Retrieve all currently active campaigns"
    )
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all currently active campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(start_date__lte=today, end_date__gte=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = CampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get upcoming campaigns",
        description="Retrieve all upcoming campaigns"
    )
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get all upcoming campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(start_date__gt=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = CampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get completed campaigns",
        description="Retrieve all completed campaigns"
    )
    @action(detail=False, methods=['get'])
    def completed(self, request):
        """Get all completed campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(end_date__lt=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = CampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get campaigns by monthly visit frequency",
        parameters=[
            OpenApiParameter(name='monthly_visit', type=int, description='Filter by monthly visit frequency (1-4)'),
        ]
    )
    @action(detail=False, methods=['get'])
    def by_monthly_visit(self, request):
        """Get campaigns grouped by monthly visit frequency"""
        monthly_visit = request.query_params.get('monthly_visit')
        
        if monthly_visit:
            try:
                monthly_visit = int(monthly_visit)
                if monthly_visit not in [1, 2, 3, 4]:
                    return Response({'error': 'Monthly visit must be 1, 2, 3, or 4'}, status=status.HTTP_400_BAD_REQUEST)
                queryset = self.get_queryset().filter(monthly_visit=monthly_visit)
            except ValueError:
                return Response({'error': 'Invalid monthly visit value'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            queryset = self.get_queryset()
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = CampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Toggle campaign active status",
        description="Toggle the active status of a campaign"
    )
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle campaign active status"""
        campaign = self.get_object()
        campaign.is_active = not campaign.is_active
        campaign.last_updated_by = request.user
        campaign.save()
        return Response({'is_active': campaign.is_active})

    @extend_schema(
        summary="Add billboard to campaign",
        request=CampaignAddBillboardSerializer,
    )
    @action(detail=True, methods=['post'])
    def add_billboard(self, request, pk=None):
        """Add a billboard to the campaign"""
        campaign = self.get_object()
        serializer = CampaignAddBillboardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        billboard_id = serializer.validated_data['billboard_id']
        try:
            billboard = Billboard.objects.get(id=billboard_id)
            success = campaign.add_billboard(billboard)
            
            if success:
                return Response({
                    'message': 'Billboard added to campaign successfully',
                    'billboard_count': campaign.billboard_count
                })
            else:
                return Response({
                    'message': 'Billboard is already in this campaign',
                    'billboard_count': campaign.billboard_count
                })
        except Billboard.DoesNotExist:
            return Response({'error': 'Billboard not found'}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        summary="Remove billboard from campaign",
        request=CampaignRemoveBillboardSerializer,
    )
    @action(detail=True, methods=['post'])
    def remove_billboard(self, request, pk=None):
        """Remove a billboard from the campaign"""
        campaign = self.get_object()
        serializer = CampaignRemoveBillboardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        billboard_id = serializer.validated_data['billboard_id']
        try:
            billboard = Billboard.objects.get(id=billboard_id)
            success = campaign.remove_billboard(billboard)
            
            if success:
                return Response({
                    'message': 'Billboard removed from campaign successfully',
                    'billboard_count': campaign.billboard_count
                })
            else:
                return Response({
                    'message': 'Billboard is not in this campaign',
                    'billboard_count': campaign.billboard_count
                })
        except Billboard.DoesNotExist:
            return Response({'error': 'Billboard not found'}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        summary="Get campaign billboards by location type",
        parameters=[
            OpenApiParameter(name='location_type', type=str, description='Filter by location type'),
        ]
    )
    @action(detail=True, methods=['get'])
    def billboards_by_location(self, request, pk=None):
        """Get campaign billboards filtered by location type"""
        campaign = self.get_object()
        location_type = request.query_params.get('location_type')
        
        if location_type:
            billboards = campaign.get_billboards_by_location(location_type)
        else:
            billboards = campaign.billboards.all()
        
        from monitoring.serializers_all.billboard import BillboardSerializer
        serializer = BillboardSerializer(billboards, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get campaign billboards by structure type",
        parameters=[
            OpenApiParameter(name='structure_type', type=str, description='Filter by structure type'),
        ]
    )
    @action(detail=True, methods=['get'])
    def billboards_by_structure(self, request, pk=None):
        """Get campaign billboards filtered by structure type"""
        campaign = self.get_object()
        structure_type = request.query_params.get('structure_type')
        
        if structure_type:
            billboards = campaign.get_billboards_by_structure(structure_type)
        else:
            billboards = campaign.billboards.all()
        
        from monitoring.serializers_all.billboard import BillboardSerializer
        serializer = BillboardSerializer(billboards, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get active billboards in campaign",
        description="Get only active billboards in the campaign"
    )
    @action(detail=True, methods=['get'])
    def active_billboards(self, request, pk=None):
        """Get only active billboards in the campaign"""
        campaign = self.get_object()
        billboards = campaign.get_active_billboards()
        
        from monitoring.serializers_all.billboard import BillboardSerializer
        serializer = BillboardSerializer(billboards, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get campaign statistics",
        description="Get comprehensive statistics about campaigns"
    )
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get campaign statistics"""
        queryset = self.get_queryset()
        
        total_campaigns = queryset.count()
        active_campaigns = queryset.filter(is_active=True).count()
        inactive_campaigns = queryset.filter(is_active=False).count()
        
        # Status breakdown
        today = timezone.now().date()
        current_campaigns = queryset.filter(start_date__lte=today, end_date__gte=today).count()
        upcoming_campaigns = queryset.filter(start_date__gt=today).count()
        completed_campaigns = queryset.filter(end_date__lt=today).count()
        
        # Monthly visit statistics
        monthly_visit_stats = queryset.values('monthly_visit').annotate(
            count=Count('id')
        ).order_by('monthly_visit')
        
        # Campaigns with billboards
        campaigns_with_billboards = queryset.filter(billboards__isnull=False).distinct().count()
        campaigns_without_billboards = queryset.filter(billboards__isnull=True).count()
        
        # Recent campaigns (last 30 days)
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        recent_campaigns = queryset.filter(created_at__gte=thirty_days_ago).count()
        
        return Response({
            'total_campaigns': total_campaigns,
            'active_campaigns': active_campaigns,
            'inactive_campaigns': inactive_campaigns,
            'current_campaigns': current_campaigns,
            'upcoming_campaigns': upcoming_campaigns,
            'completed_campaigns': completed_campaigns,
            'campaigns_with_billboards': campaigns_with_billboards,
            'campaigns_without_billboards': campaigns_without_billboards,
            'recent_campaigns': recent_campaigns,
            'monthly_visit_stats': monthly_visit_stats,
        }) 