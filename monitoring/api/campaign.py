from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample

from monitoring.models import Campaign, Billboard
from monitoring.serializers_all.campaign import (
    MonitoringCampaignSerializer, MonitoringCampaignListSerializer, MonitoringCampaignCreateSerializer,
    MonitoringCampaignUpdateSerializer, MonitoringCampaignPartialUpdateSerializer, MonitoringCampaignFilterSerializer,
    MonitoringCampaignAddBillboardSerializer, MonitoringCampaignRemoveBillboardSerializer
)
from shared.pagination import CustomPageNumberPagination


@extend_schema(
    tags=['Monitoring-Campaigns'],
    summary="Monitoring Campaign Management",
    description="""
    **Monitoring Campaign Management API**
    
    This API provides CRUD operations for managing monitoring campaigns.
    
    **Features:**
    - Create new monitoring campaigns
    - Retrieve campaign details and lists
    - Update campaign information
    - Delete campaigns
    - Manage billboard associations
    
    **Supported Operations:**
    - `GET /api/monitoring/campaigns/` - List all campaigns
    - `GET /api/monitoring/campaigns/{id}/` - Get specific campaign details
    - `POST /api/monitoring/campaigns/` - Create new campaign
    - `PATCH /api/monitoring/campaigns/{id}/` - Update campaign (partial)
    - `DELETE /api/monitoring/campaigns/{id}/` - Delete campaign
    """
)
class CampaignViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Monitoring Campaign CRUD operations with filtering and search
    """
    queryset = Campaign.objects.all()
    serializer_class = MonitoringCampaignSerializer
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'is_active', 'monthly_visit'
    ]
    search_fields = ['name', 'description']
    ordering_fields = [
        'name', 'start_date', 'end_date', 'created_at', 'updated_at'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer class based on action"""
        if self.action == 'list':
            return MonitoringCampaignListSerializer
        elif self.action == 'create':
            return MonitoringCampaignCreateSerializer
        elif self.action == 'update':
            return MonitoringCampaignUpdateSerializer
        elif self.action == 'partial_update':
            return MonitoringCampaignPartialUpdateSerializer
        elif self.action == 'add_billboard':
            return MonitoringCampaignAddBillboardSerializer
        elif self.action == 'remove_billboard':
            return MonitoringCampaignRemoveBillboardSerializer
        return MonitoringCampaignSerializer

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
        filter_serializer = MonitoringCampaignFilterSerializer(data=self.request.query_params)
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
            
            # Active status filter
            if filters.get('is_active') is not None:
                queryset = queryset.filter(is_active=filters['is_active'])
            
            # Date range filters
            if filters.get('start_date'):
                queryset = queryset.filter(start_date__gte=filters['start_date'])
            if filters.get('end_date'):
                queryset = queryset.filter(end_date__lte=filters['end_date'])
            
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
        summary="List monitoring campaigns",
        description="Get a paginated list of all monitoring campaigns",
        parameters=[
            OpenApiParameter(name='name', type=str, description='Filter by campaign name'),
            OpenApiParameter(name='status', type=str, description='Filter by status (active, upcoming, completed)'),
            OpenApiParameter(name='is_active', type=bool, description='Filter by active status'),
            OpenApiParameter(name='monthly_visit', type=int, description='Filter by monthly visits'),
            OpenApiParameter(name='search', type=str, description='Search in name and description'),
            OpenApiParameter(name='page', type=int, description='Page number'),
            OpenApiParameter(name='page_size', type=int, description='Number of results per page'),
        ],
        responses={200: MonitoringCampaignListSerializer(many=True)}
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Get monitoring campaign details",
        description="Get detailed information about a specific monitoring campaign",
        responses={200: MonitoringCampaignSerializer}
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary="Create new monitoring campaign",
        description="Create a new monitoring campaign",
        request=MonitoringCampaignCreateSerializer,
        responses={201: MonitoringCampaignSerializer}
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Update monitoring campaign",
        description="Update monitoring campaign information",
        request=MonitoringCampaignUpdateSerializer,
        responses={200: MonitoringCampaignSerializer}
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary="Partial update monitoring campaign",
        description="Partially update monitoring campaign fields",
        request=MonitoringCampaignPartialUpdateSerializer,
        responses={200: MonitoringCampaignSerializer}
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        summary="Delete monitoring campaign",
        description="Delete a monitoring campaign permanently",
        responses={
            204: {"description": "Campaign deleted successfully"},
            404: {"description": "Campaign not found"}
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @extend_schema(
        summary="Get active monitoring campaigns",
        description="Retrieve all currently active monitoring campaigns"
    )
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all currently active monitoring campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(start_date__lte=today, end_date__gte=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = MonitoringCampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = MonitoringCampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get upcoming monitoring campaigns",
        description="Retrieve all upcoming monitoring campaigns"
    )
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get all upcoming monitoring campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(start_date__gt=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = MonitoringCampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = MonitoringCampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get completed monitoring campaigns",
        description="Retrieve all completed monitoring campaigns"
    )
    @action(detail=False, methods=['get'])
    def completed(self, request):
        """Get all completed monitoring campaigns"""
        today = timezone.now().date()
        queryset = self.get_queryset().filter(end_date__lt=today)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = MonitoringCampaignListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = MonitoringCampaignListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Toggle monitoring campaign active status",
        description="Toggle the active status of a monitoring campaign"
    )
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle monitoring campaign active status"""
        campaign = self.get_object()
        campaign.is_active = not campaign.is_active
        campaign.last_updated_by = request.user
        campaign.save()
        return Response({'is_active': campaign.is_active})

    @extend_schema(
        summary="Add billboard to monitoring campaign",
        request=MonitoringCampaignAddBillboardSerializer,
    )
    @action(detail=True, methods=['post'])
    def add_billboard(self, request, pk=None):
        """Add a billboard to the monitoring campaign"""
        campaign = self.get_object()
        serializer = MonitoringCampaignAddBillboardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        billboard_id = serializer.validated_data['billboard_id']
        try:
            billboard = Billboard.objects.get(id=billboard_id)
            success = campaign.add_billboard(billboard)
            
            if success:
                return Response({
                    'message': 'Billboard added to monitoring campaign successfully',
                    'billboard_count': campaign.billboard_count
                })
            else:
                return Response({
                    'message': 'Billboard is already in this monitoring campaign',
                    'billboard_count': campaign.billboard_count
                })
        except Billboard.DoesNotExist:
            return Response({'error': 'Billboard not found'}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        summary="Remove billboard from monitoring campaign",
        request=MonitoringCampaignRemoveBillboardSerializer,
    )
    @action(detail=True, methods=['post'])
    def remove_billboard(self, request, pk=None):
        """Remove a billboard from the monitoring campaign"""
        campaign = self.get_object()
        serializer = MonitoringCampaignRemoveBillboardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        billboard_id = serializer.validated_data['billboard_id']
        try:
            billboard = Billboard.objects.get(id=billboard_id)
            success = campaign.remove_billboard(billboard)
            
            if success:
                return Response({
                    'message': 'Billboard removed from monitoring campaign successfully',
                    'billboard_count': campaign.billboard_count
                })
            else:
                return Response({
                    'message': 'Billboard is not in this monitoring campaign',
                    'billboard_count': campaign.billboard_count
                })
        except Billboard.DoesNotExist:
            return Response({'error': 'Billboard not found'}, status=status.HTTP_404_NOT_FOUND) 