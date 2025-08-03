from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter

from measurement.models import Campaign, Billboard
from measurement.serializers_all.campaign import (
    CampaignSerializer, CampaignListSerializer, CampaignCreateSerializer,
    CampaignUpdateSerializer, CampaignPartialUpdateSerializer, CampaignFilterSerializer
)
from shared.pagination import CustomPageNumberPagination


@extend_schema(
    tags=['Measurement-Campaigns'],
    summary="Measurement Campaign Management",
    description="""
    **Measurement Campaign Management API**
    
    This API provides basic CRUD operations for managing measurement campaigns.
    
    **Features:**
    - Create new measurement campaigns
    - Retrieve campaign details and lists
    - Update campaign information
    - Delete campaigns
    
    **Supported Operations:**
    - `GET /api/measurement/campaigns/` - List all campaigns
    - `GET /api/measurement/campaigns/{id}/` - Get specific campaign details
    - `POST /api/measurement/campaigns/` - Create new campaign
    - `PUT /api/measurement/campaigns/{id}/` - Update campaign
    - `DELETE /api/measurement/campaigns/{id}/` - Delete campaign
    """
)
class CampaignViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Measurement Campaign CRUD operations with filtering and search
    """
    queryset = Campaign.objects.all()
    serializer_class = CampaignSerializer
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'is_active'
    ]
    search_fields = ['name', 'description']
    ordering_fields = [
        'name', 'start_date', 'end_date', 'created_at', 'updated_at'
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
        summary="List measurement campaigns",
        description="Get a paginated list of all measurement campaigns",
        parameters=[
            OpenApiParameter(name='name', type=str, description='Filter by campaign name'),
            OpenApiParameter(name='status', type=str, description='Filter by status (active, upcoming, completed)'),
            OpenApiParameter(name='is_active', type=bool, description='Filter by active status'),
            OpenApiParameter(name='search', type=str, description='Search in name and description'),
            OpenApiParameter(name='page', type=int, description='Page number'),
            OpenApiParameter(name='page_size', type=int, description='Number of results per page'),
        ],
        responses={200: CampaignListSerializer(many=True)}
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Get measurement campaign details",
        description="Get detailed information about a specific measurement campaign",
        responses={200: CampaignSerializer}
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary="Create new measurement campaign",
        description="Create a new measurement campaign",
        request=CampaignCreateSerializer,
        responses={201: CampaignSerializer}
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Update measurement campaign",
        description="Update measurement campaign information",
        request=CampaignUpdateSerializer,
        responses={200: CampaignSerializer}
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary="Partial update measurement campaign",
        description="Partially update measurement campaign fields",
        request=CampaignPartialUpdateSerializer,
        responses={200: CampaignSerializer}
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        summary="Delete measurement campaign",
        description="Delete a measurement campaign permanently",
        responses={
            204: {"description": "Campaign deleted successfully"},
            404: {"description": "Campaign not found"}
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)