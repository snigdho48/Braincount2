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
    MonitoringCampaignAddBillboardSerializer, MonitoringCampaignRemoveBillboardSerializer,
    MonitoringCampaignXlsxUploadSerializer, MonitoringCampaignXlsxUpdateSerializer, MonitoringCampaignXlsxResponseSerializer)
from shared.pagination import CustomPageNumberPagination


@extend_schema(
    tags=['Monitoring-Campaigns'],
    summary="Monitoring Campaign Management",
    description="""
    **Monitoring Campaign Management API**
    
    This API provides comprehensive CRUD operations for managing monitoring campaigns
    with integrated XLSX data upload, compression capabilities, and billboard management.
    
    **Features:**
    - Create new monitoring campaigns with XLSX data and billboard associations
    - Retrieve campaign details and lists with full billboard information
    - Update campaign information with XLSX data updates and billboard management
    - Delete campaigns
    - XLSX data compression and storage
    - Billboard association management (add/remove billboards)
    - Monthly visit tracking
    - Smart user assignment based on user role
    - Campaign status tracking (active, upcoming, completed)
    - Duration and visit calculations
    
    **XLSX Integration:**
    - Base64 encoded JSON data upload
    - Optional gzip compression with configurable quality
    - Automatic data validation and processing
    - Update history tracking for XLSX data
    - Support for both XLSX files and JSON data
    
    **Billboard Management:**
    - Associate billboards during campaign creation
    - Update billboard associations during campaign updates
    - Add/remove individual billboards via dedicated endpoints
    - Billboard validation and ownership checks
    
    **Supported Operations:**
    - `GET /api/monitoring/campaigns/` - List all campaigns
    - `GET /api/monitoring/campaigns/{id}/` - Get specific campaign details
    - `POST /api/monitoring/campaigns/` - Create new campaign with optional XLSX data and billboards
    - `PUT /api/monitoring/campaigns/{id}/` - Update campaign with optional XLSX data and billboards
    - `PATCH /api/monitoring/campaigns/{id}/` - Partial update with optional XLSX data and billboards
    - `DELETE /api/monitoring/campaigns/{id}/` - Delete campaign
    - `POST /api/monitoring/campaigns/{id}/add_billboard/` - Add billboard to campaign
    - `POST /api/monitoring/campaigns/{id}/remove_billboard/` - Remove billboard from campaign
    - `POST /api/monitoring/campaigns/{id}/upload-xlsx/` - Upload XLSX data
    - `PUT /api/monitoring/campaigns/{id}/update-xlsx/` - Update XLSX data
    - `GET /api/monitoring/campaigns/{id}/get-xlsx-data/` - Get XLSX data
    - `DELETE /api/monitoring/campaigns/{id}/clear-xlsx-data/` - Clear XLSX data
    
    **User Assignment Logic:**
    - **Client Users**: Automatically assigned to their own campaigns
    - **Admin/Staff Users**: Can assign campaigns to specific users via `user_id` parameter
    - **Default Behavior**: If no `user_id` provided, assigns to current user
    
    **Usage Examples:**
    
    **Create Campaign with Billboards and XLSX (Client User):**
    ```bash
    POST /api/monitoring/campaigns/
    {
        "name": "Dhaka Monitoring Campaign",
        "description": "Comprehensive monitoring campaign for Dhaka city area",
        "start_date": "2024-01-01T00:00:00",
        "end_date": "2024-12-31T23:59:59",
        "monthly_visit": 2,
        "is_active": true,
        "billboard_ids": [1, 2, 3],
        "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUiLCAidmFsdWUiOiAxMjN9",
        "xlsx_compress": true,
        "xlsx_quality": 85
    }
    ```
    
    **Create Campaign with Billboards and XLSX (Admin User):**
    ```bash
    POST /api/monitoring/campaigns/
    {
        "name": "Client Monitoring Campaign",
        "description": "Monitoring campaign assigned to specific client",
        "start_date": "2024-01-01",
        "end_date": "2024-12-31",
        "monthly_visit": 2,
        "is_active": true,
        "billboard_ids": [4, 5, 6],
        "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUiLCAidmFsdWUiOiAxMjN9",
        "xlsx_compress": true,
        "xlsx_quality": 85,
        "user_id": 5
    }
    ```
    
    **Update Campaign with Billboards and XLSX:**
    ```bash
    PUT /api/monitoring/campaigns/1/
    {
        "name": "Updated Monitoring Campaign",
        "description": "Updated description",
        "start_date": "2024-01-01T00:00:00",
        "end_date": "2024-12-31T23:59:59",
        "monthly_visit": 3,
        "billboard_ids": [1, 2, 3, 4],
        "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
        "xlsx_compress": true,
        "xlsx_quality": 90
    }
    ```
    
    **Partial Update with Billboards:**
    ```bash
    PATCH /api/monitoring/campaigns/1/
    {
        "name": "Updated Campaign Name",
        "start_date": "2024-01-01T00:00:00",
        "billboard_ids": [1, 2],
        "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
        "xlsx_compress": false
    }
    ```
    
    **Add Billboard to Campaign:**
    ```bash
    POST /api/monitoring/campaigns/1/add_billboard/
    {
        "billboard_id": 5
    }
    ```
    
    **Remove Billboard from Campaign:**
    ```bash
    POST /api/monitoring/campaigns/1/remove_billboard/
    {
        "billboard_id": 3
    }
    ```
    
    **Date Format Support:**
    - **Date Only**: `YYYY-MM-DD` (e.g., "2024-01-01")
    - **Date and Time**: `YYYY-MM-DDTHH:MM:SS` (e.g., "2024-01-01T00:00:00")
    - **Date and Time with Timezone**: `YYYY-MM-DDTHH:MM:SSZ` (e.g., "2024-01-01T00:00:00Z")
    - **Alternative Formats**: `YYYY/MM/DD`, `DD/MM/YYYY`, `MM/DD/YYYY`
    
    **XLSX Data Format:**
    - Base64 encoded JSON data or XLSX file data
    - Supports data URL format: `data:application/json;base64,<data>` or `data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,<data>`
    - Compression quality: 1-100 (higher = better compression)
    - Automatic validation of JSON structure or XLSX file format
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
        elif self.action == 'upload_xlsx':
            return MonitoringCampaignXlsxUploadSerializer
        elif self.action == 'update_xlsx':
            return MonitoringCampaignXlsxUpdateSerializer
        elif self.action == 'get_xlsx_data':
            return MonitoringCampaignXlsxResponseSerializer
        return MonitoringCampaignSerializer

    def get_queryset(self):
        """Custom queryset with filtering and user-based access control"""
        # Start with base queryset
        queryset = Campaign.objects.select_related('user', 'created_by', 'last_updated_by').prefetch_related('billboards')
        
        # Apply user-based filtering
        user = self.request.user
        if user.is_authenticated:
            # Check if user is admin (superuser, staff, or admin group)
            if user.is_superuser or user.is_staff or user.groups.filter(name='admin').exists():
                # Admin can see all campaigns
                pass
            else:
                # Regular users can only see their own campaigns
                queryset = queryset.filter(user=user)
        
        # Apply custom filters
        query_params = getattr(self.request, 'query_params', {})
        filter_serializer = MonitoringCampaignFilterSerializer(data=query_params)
        if filter_serializer.is_valid():
            filters = filter_serializer.validated_data
            
            # Name filter (case-insensitive)
            if filters.get('name',None):
                queryset = queryset.filter(name__icontains=filters['name'])
            
            # Status filter
            if filters.get('status',None):
                status_filter = filters['status']
                today = timezone.now().date()
                
                if status_filter == 'active':
                    queryset = queryset.filter(start_date__lte=today, end_date__gte=today)
                elif status_filter == 'upcoming':
                    queryset = queryset.filter(start_date__gt=today)
                elif status_filter == 'completed':
                    queryset = queryset.filter(end_date__lt=today)
            
            # Active status filter
            if filters.get('is_active',None) is not None:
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
        description="""
        Create a new monitoring campaign with optional XLSX data upload and billboard associations.
        
        This endpoint allows you to create a new monitoring campaign and optionally upload XLSX data
        that has been converted to JSON and encoded as base64. The data can be compressed
        to save storage space. You can also associate billboards with the campaign during creation.
        
        **Features:**
        - Campaign creation with basic information
        - Optional billboard associations during creation
        - Optional XLSX data upload with compression
        - Monthly visit configuration
        - Automatic data validation and processing
        - Smart user assignment based on user role
        - Billboard ownership validation
        
        **Billboard Management:**
        - Associate multiple billboards using `billboard_ids` array
        - Billboard ownership validation (billboards must belong to the target user)
        - Automatic billboard association during campaign creation
        
        **XLSX Data:**
        - Accepts base64 encoded JSON data or XLSX file data
        - Supports data URL format: `data:application/json;base64,<data>` or `data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,<data>`
        - Optional gzip compression with configurable quality
        - Automatic validation of JSON structure or XLSX file format
        
        **User Assignment:**
        - **Client Users**: Automatically assigned to their own campaigns
        - **Admin/Staff Users**: Can assign campaigns to specific users via `user_id` parameter
        - **Default Behavior**: If no `user_id` provided, assigns to current user
        """,
        request=MonitoringCampaignCreateSerializer,
        responses={201: MonitoringCampaignSerializer},
        examples=[
            OpenApiExample(
                'Create Monitoring Campaign with Billboards and XLSX (Client User - Date Only)',
                value={
                    "name": "Dhaka Monitoring Campaign",
                    "description": "Comprehensive monitoring campaign for Dhaka city area",
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                    "monthly_visit": 2,
                    "is_active": True,
                    "billboard_ids": [1, 2, 3],
                    "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "xlsx_compress": True,
                    "xlsx_quality": 85
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Monitoring Campaign with Billboards and XLSX (Client User - Date Time)',
                value={
                    "name": "Dhaka Monitoring Campaign",
                    "description": "Comprehensive monitoring campaign for Dhaka city area",
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-12-31T23:59:59",
                    "monthly_visit": 2,
                    "is_active": True,
                    "billboard_ids": [1, 2, 3],
                    "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "xlsx_compress": True,
                    "xlsx_quality": 85
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Monitoring Campaign with Billboards and XLSX (Admin User)',
                value={
                    "name": "Client Monitoring Campaign",
                    "description": "Monitoring campaign assigned to specific client",
                    "start_date": "2024-01-01T00:00:00Z",
                    "end_date": "2024-12-31T23:59:59Z",
                    "monthly_visit": 2,
                    "is_active": True,
                    "billboard_ids": [4, 5, 6],
                    "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "xlsx_compress": True,
                    "xlsx_quality": 85,
                    "user_id": 5
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Monitoring Campaign with Billboards Only',
                value={
                    "name": "Basic Monitoring Campaign",
                    "description": "Simple monitoring campaign with billboards but no XLSX data",
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                    "monthly_visit": 1,
                    "is_active": True,
                    "billboard_ids": [1, 2]
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Monitoring Campaign without Billboards or XLSX',
                value={
                    "name": "Basic Monitoring Campaign",
                    "description": "Simple monitoring campaign without billboards or XLSX data",
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                    "monthly_visit": 1,
                    "is_active": True
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Update monitoring campaign",
        description="""
        Update monitoring campaign information with optional XLSX data upload/update and billboard management.
        
        This endpoint allows you to update monitoring campaign information and optionally upload new XLSX data
        or update existing XLSX data. The system automatically detects whether to create new XLSX data
        or update existing data based on whether the campaign already has XLSX data. You can also update
        billboard associations during the update.
        
        **Features:**
        - Campaign information updates
        - Optional billboard association updates
        - Optional XLSX data upload/update with compression
        - Monthly visit configuration updates
        - Automatic detection of new vs existing XLSX data
        - Update history tracking for XLSX data
        - Billboard ownership validation
        
        **Billboard Management:**
        - Update billboard associations using `billboard_ids` array
        - Complete replacement of existing billboard associations
        - Billboard ownership validation (billboards must belong to the target user)
        - If `billboard_ids` is provided, it replaces all existing associations
        
        **XLSX Data Handling:**
        - If no existing XLSX data: Creates new XLSX data
        - If existing XLSX data: Updates existing data with history tracking
        - Accepts base64 encoded JSON data or XLSX file data
        - Supports data URL format: `data:application/json;base64,<data>` or `data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,<data>`
        - Optional gzip compression with configurable quality
        """,
        request=MonitoringCampaignUpdateSerializer,
        responses={200: MonitoringCampaignSerializer},
        examples=[
            OpenApiExample(
                'Update Monitoring Campaign with Billboards and XLSX (Date Only)',
                value={
                    "name": "Updated Dhaka Monitoring Campaign",
                    "description": "Updated monitoring campaign description",
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31",
                    "monthly_visit": 3,
                    "billboard_ids": [1, 2, 3, 4],
                    "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "xlsx_compress": True,
                    "xlsx_quality": 90
                },
                request_only=True
            ),
            OpenApiExample(
                'Update Monitoring Campaign with Billboards and XLSX (Date Time)',
                value={
                    "name": "Updated Dhaka Monitoring Campaign",
                    "description": "Updated monitoring campaign description",
                    "start_date": "2024-01-01T00:00:00",
                    "end_date": "2024-12-31T23:59:59",
                    "monthly_visit": 3,
                    "billboard_ids": [1, 2, 3, 4],
                    "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "xlsx_compress": True,
                    "xlsx_quality": 90
                },
                request_only=True
            ),
            OpenApiExample(
                'Update Monitoring Campaign with Billboards Only',
                value={
                    "name": "Updated Monitoring Campaign",
                    "description": "Updated description with billboard changes",
                    "monthly_visit": 2,
                    "is_active": True,
                    "billboard_ids": [1, 2]
                },
                request_only=True
            ),
            OpenApiExample(
                'Update Monitoring Campaign without Billboards or XLSX',
                value={
                    "name": "Updated Monitoring Campaign",
                    "description": "Updated description only",
                    "monthly_visit": 2,
                    "is_active": False
                },
                request_only=True
            )
        ]
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary="Partial update monitoring campaign",
        description="""
        Partially update monitoring campaign fields with optional XLSX data upload/update.
        
        This endpoint allows you to update specific monitoring campaign fields and optionally upload new XLSX data
        or update existing XLSX data. Only the provided fields will be updated, leaving other fields unchanged.
        
        **Features:**
        - Partial campaign field updates
        - Optional XLSX data upload/update with compression
        - Automatic detection of new vs existing XLSX data
        - Update history tracking for XLSX data
        - Non-destructive updates (only specified fields are changed)
        
        **XLSX Data Handling:**
        - If no existing XLSX data: Creates new XLSX data
        - If existing XLSX data: Updates existing data with history tracking
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Optional gzip compression with configurable quality
        """,
        request=MonitoringCampaignPartialUpdateSerializer,
        responses={200: MonitoringCampaignSerializer},
        examples=[
            OpenApiExample(
                'Partial Update with XLSX',
                value={
                    "name": "Updated Monitoring Campaign Name",
                    "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
                    "xlsx_compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Partial Update without XLSX',
                value={
                    "description": "Updated description only",
                    "monthly_visit": 2,
                    "is_active": False
                },
                request_only=True
            )
        ]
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

    @extend_schema(
        summary="Upload XLSX data to monitoring campaign",
        description="""
        Upload XLSX data as base64 encoded JSON with optional compression.
        
        This endpoint allows you to upload XLSX data that has been converted to JSON and encoded as base64.
        The data can be compressed to save storage space.
        
        **Features:**
        - Base64 encoded JSON data upload
        - Optional gzip compression with configurable quality
        - Automatic data validation and processing
        - Error handling with detailed error messages
        
        **Data Format:**
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Compression quality: 1-100 (higher = better compression)
        - Automatic validation of JSON structure
        """,
        request=MonitoringCampaignXlsxUploadSerializer,
        responses={
            200: MonitoringCampaignXlsxResponseSerializer,
            400: {"description": "Invalid data format or validation error"},
            404: {"description": "Campaign not found"}
        },
        examples=[
            OpenApiExample(
                'Upload XLSX Data with Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "compress": True,
                    "quality": 85
                },
                request_only=True
            ),
            OpenApiExample(
                'Upload XLSX Data without Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Successful Upload Response',
                value={
                    "message": "XLSX data uploaded successfully",
                    "campaign_id": 1,
                    "data_size": 1024,
                    "compressed": True,
                    "compression_ratio": 0.75,
                    "data_type": "xlsx_json"
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['post'], url_path='upload-xlsx')
    def upload_xlsx(self, request, pk=None):
        """Upload XLSX data to a specific monitoring campaign"""
        campaign = self.get_object()
        
        serializer = MonitoringCampaignXlsxUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        base64_data = serializer.validated_data['base64_data']
        compress = serializer.validated_data.get('compress', True)
        quality = serializer.validated_data.get('quality', 85)
        
        try:
            result = campaign.upload_xlsx_data(base64_data, compress, quality)
            return Response({
                'message': 'XLSX data uploaded successfully',
                'campaign_id': campaign.id,
                **result
            })
        except Exception as e:
            return Response({
                'error': f'Failed to upload XLSX data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Update XLSX data in monitoring campaign",
        description="""
        Update existing XLSX data with new base64 encoded JSON and compression.
        
        This endpoint allows you to replace the existing XLSX data in a monitoring campaign
        with new data. The existing data will be replaced entirely.
        
        **Features:**
        - Replace existing XLSX data with new base64 encoded JSON
        - Optional gzip compression with configurable quality
        - Automatic data validation and processing
        - Update history tracking
        - Error handling with detailed error messages
        
        **Data Format:**
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Compression quality: 1-100 (higher = better compression)
        - Automatic validation of JSON structure
        
        **Note:** This endpoint requires that the campaign already has existing XLSX data.
        If no existing data is found, use the upload-xlsx endpoint instead.
        """,
        request=MonitoringCampaignXlsxUpdateSerializer,
        responses={
            200: MonitoringCampaignXlsxResponseSerializer,
            400: {"description": "Invalid data format or validation error"},
            404: {"description": "Campaign not found"},
            409: {"description": "No existing XLSX data found"}
        },
        examples=[
            OpenApiExample(
                'Update XLSX Data with Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "compress": True,
                    "quality": 90
                },
                request_only=True
            ),
            OpenApiExample(
                'Update XLSX Data without Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Successful Update Response',
                value={
                    "message": "XLSX data updated successfully",
                    "campaign_id": 1,
                    "data_size": 2048,
                    "compressed": True,
                    "compression_ratio": 0.8,
                    "data_type": "xlsx_json",
                    "update_history": True
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['put'], url_path='update-xlsx')
    def update_xlsx(self, request, pk=None):
        """Update XLSX data in a specific monitoring campaign"""
        campaign = self.get_object()
        
        # Check if campaign has existing XLSX data
        if not campaign.xlsx_data:
            return Response({
                'error': 'No existing XLSX data found. Use upload-xlsx endpoint to create new data.'
            }, status=status.HTTP_409_CONFLICT)
        
        serializer = MonitoringCampaignXlsxUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        base64_data = serializer.validated_data['base64_data']
        compress = serializer.validated_data.get('compress', True)
        quality = serializer.validated_data.get('quality', 85)
        
        try:
            result = campaign.update_xlsx_data(base64_data, compress, quality)
            return Response({
                'message': 'XLSX data updated successfully',
                'campaign_id': campaign.id,
                **result
            })
        except Exception as e:
            return Response({
                'error': f'Failed to update XLSX data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Get XLSX data from monitoring campaign",
        description="""
        Retrieve XLSX data from a monitoring campaign with optional decompression.
        
        This endpoint allows you to retrieve the XLSX data stored in a monitoring campaign.
        The data can be returned in its original compressed format or decompressed.
        
        **Features:**
        - Retrieve XLSX data with optional decompression
        - Support for both compressed and uncompressed data
        - Automatic decompression when requested
        - Data format validation
        
        **Response Format:**
        - Returns the XLSX data in JSON format
        - Includes metadata about the data (size, compression status, etc.)
        - Handles both compressed and uncompressed data automatically
        """,
        parameters=[
            OpenApiParameter(
                name='decompress',
                type=bool,
                description='Whether to decompress the data (default: true)',
                default=True
            )
        ],
        responses={
            200: MonitoringCampaignXlsxResponseSerializer,
            404: {"description": "Campaign not found or no XLSX data available"}
        },
        examples=[
            OpenApiExample(
                'Get Decompressed XLSX Data',
                value={
                    "data": {"name": "Example Data", "value": 123},
                    "campaign_id": 1,
                    "data_size": 1024,
                    "compressed": False,
                    "data_type": "xlsx_json"
                },
                response_only=True
            ),
            OpenApiExample(
                'Get Compressed XLSX Data',
                value={
                    "data": "H4sIAAAAAAAAA6pWyk9JVbJSMjIwMLBQqgUA...",
                    "campaign_id": 1,
                    "data_size": 256,
                    "compressed": True,
                    "data_type": "xlsx_json"
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['get'], url_path='get-xlsx-data')
    def get_xlsx_data(self, request, pk=None):
        """Get XLSX data from a specific monitoring campaign"""
        campaign = self.get_object()
        
        # Check if campaign has XLSX data
        if not campaign.xlsx_data:
            return Response({
                'error': 'No XLSX data found for this monitoring campaign'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Get decompress parameter
        decompress = request.query_params.get('decompress', 'true').lower() == 'true'
        
        try:
            data = campaign.get_xlsx_data(decompress=decompress)
            return Response({
                'data': data,
                'campaign_id': campaign.id,
                'data_size': len(str(campaign.xlsx_data)),
                'compressed': campaign.xlsx_data.get('compressed_data') is not None,
                'data_type': 'xlsx_json'
            })
        except Exception as e:
            return Response({
                'error': f'Failed to retrieve XLSX data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Clear XLSX data from monitoring campaign",
        description="""
        Remove all XLSX data from a monitoring campaign.
        
        This endpoint allows you to completely remove the XLSX data stored in a monitoring campaign.
        This action is irreversible and will permanently delete the data.
        
        **Features:**
        - Complete removal of XLSX data
        - Irreversible operation
        - Automatic cleanup of storage space
        
        **Note:** This action cannot be undone. Make sure you have a backup if needed.
        """,
        responses={
            200: {"description": "XLSX data cleared successfully"},
            404: {"description": "Campaign not found"}
        },
        examples=[
            OpenApiExample(
                'Successful Clear Response',
                value={
                    "message": "XLSX data cleared successfully",
                    "campaign_id": 1
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['delete'], url_path='clear-xlsx-data')
    def clear_xlsx_data(self, request, pk=None):
        """Clear XLSX data from a specific monitoring campaign"""
        campaign = self.get_object()
        
        # Check if campaign has XLSX data
        if not campaign.xlsx_data:
            return Response({
                'error': 'No XLSX data found for this monitoring campaign'
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            campaign.clear_xlsx_data()
            return Response({
                'message': 'XLSX data cleared successfully',
                'campaign_id': campaign.id
            })
        except Exception as e:
            return Response({
                'error': f'Failed to clear XLSX data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST) 