from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter,OpenApiExample

from measurement.models import Campaign, Billboard
from measurement.serializers_all.campaign import (
    CampaignSerializer, CampaignListSerializer, CampaignCreateSerializer,
    CampaignUpdateSerializer, CampaignPartialUpdateSerializer, CampaignFilterSerializer,
    CampaignXlsxUploadSerializer, CampaignXlsxUpdateSerializer, CampaignXlsxResponseSerializer
)
from shared.pagination import CustomPageNumberPagination


@extend_schema(
    tags=['Measurement-Campaigns'],
    summary="Measurement Campaign Management",
    description="""
    **Measurement Campaign Management API**
    
    This API provides comprehensive CRUD operations for managing measurement campaigns
    with integrated XLSX data upload and compression capabilities.
    
    **Features:**
    - Create new measurement campaigns with XLSX data
    - Retrieve campaign details and lists
    - Update campaign information with XLSX data updates
    - Delete campaigns
    - XLSX data compression and storage
    - Billboard association management
    - Smart user assignment based on user role
    
    **XLSX Integration:**
    - Base64 encoded JSON data upload
    - Optional gzip compression with configurable quality
    - Automatic data validation and processing
    - Update history tracking for XLSX data
    
    **Supported Operations:**
    - `GET /api/measurement/campaigns/` - List all campaigns
    - `GET /api/measurement/campaigns/{id}/` - Get specific campaign details
    - `POST /api/measurement/campaigns/` - Create new campaign with optional XLSX data
    - `PUT /api/measurement/campaigns/{id}/` - Update campaign with optional XLSX data
    - `PATCH /api/measurement/campaigns/{id}/` - Partial update with optional XLSX data
    - `DELETE /api/measurement/campaigns/{id}/` - Delete campaign
    
    **User Assignment Logic:**
    - **Client Users**: Automatically assigned to their own campaigns
    - **Admin/Staff Users**: Can assign campaigns to specific users via `user_id` parameter
    - **Default Behavior**: If no `user_id` provided, assigns to current user
    
    **Usage Examples:**
    
    **Create Campaign with XLSX (Client User):**
    ```bash
    POST /api/measurement/campaigns/
    {
        "name": "Dhaka City Campaign",
        "description": "Comprehensive campaign for Dhaka city area",
        "start_date": "2024-01-01T00:00:00Z",
        "end_date": "2024-12-31T23:59:59Z",
        "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUiLCAidmFsdWUiOiAxMjN9",
        "xlsx_compress": true,
        "xlsx_quality": 85,
                            "billboard_ids": [1, 2, 3]
    }
    ```
    
    **Create Campaign with XLSX (Admin User):**
    ```bash
    POST /api/measurement/campaigns/
    {
        "name": "Client Campaign",
        "description": "Campaign assigned to specific client",
        "start_date": "2024-01-01T00:00:00Z",
        "end_date": "2024-12-31T23:59:59Z",
        "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUiLCAidmFsdWUiOiAxMjN9",
        "xlsx_compress": true,
        "xlsx_quality": 85,
        "billboard_ids": [1, 2, 3],
        "user_id": 5  // Assign to specific user
    }
    ```
    
    **Update Campaign with XLSX:**
    ```bash
    PUT /api/measurement/campaigns/1/
    {
        "name": "Updated Campaign",
        "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
        "xlsx_compress": true,
        "xlsx_quality": 90
    }
    ```
    
    **Partial Update with XLSX:**
    ```bash
    PATCH /api/measurement/campaigns/1/
    {
        "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
        "xlsx_compress": false
    }
    ```
    
    **XLSX Data Format:**
    - Base64 encoded JSON data
    - Supports data URL format: `data:application/json;base64,<data>`
    - Compression quality: 1-100 (higher = better compression)
    - Automatic validation of JSON structure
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
            if user.is_superuser or user.is_staff or user.groups.filter(name='admin').exists():
                # Admin can see all campaigns
                queryset = queryset.all()
            else:
                # Regular users can only see their own campaigns
                queryset = queryset.filter(user=user)
        
        # Apply custom filters
        query_params = getattr(self.request, 'query_params', {})
        filter_serializer = CampaignFilterSerializer(data=query_params)
        if filter_serializer.is_valid():
            filters = filter_serializer.validated_data
            
            
            # Name filter (case-insensitive)
            if filters.get('name',None) is not None:
                queryset = queryset.filter(name__icontains=filters['name'])
            
            # Status filter
            if filters.get('status',None) is not None:
                status_filter = filters['status']
                today = timezone.now().date()
                
                if status_filter == 'active':
                    # Filter campaigns that are currently running (based on dates)
                    queryset = queryset.filter(start_date__date__lte=today, end_date__date__gte=today)
                elif status_filter == 'inactive':
                    # Filter campaigns that are not active
                    queryset = queryset.filter(is_active=False)
                elif status_filter == 'rejected':
                    # Filter campaigns with rejected status
                    queryset = queryset.filter(status='rejected')
                elif status_filter == 'under_review':
                    # Filter campaigns with under_review status
                    queryset = queryset.filter(status='under_review')
            
            # Active status filter
            if filters.get('is_active',None) is not None:
                queryset = queryset.filter(is_active=filters['is_active'])
            
            # Date range filters
            if filters.get('start_date',None):
                queryset = queryset.filter(start_date__gte=filters['start_date'])
            if filters.get('end_date'):
                queryset = queryset.filter(end_date__lte=filters['end_date'])
            

        else:
            # If filter serializer is invalid, log the errors for debugging
            print(f"Filter serializer errors: {filter_serializer.errors}")
        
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
            OpenApiParameter(name='start_date', type=int, description='Campaign Start Date'),
            OpenApiParameter(name='end_date', type=int, description='Campaign End Date'),
            OpenApiParameter(name='status', type=str, description='Filter by status (active, inactive, rejected, under_review)'),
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
        description="""
        Create a new measurement campaign with optional XLSX data upload.
        
        This endpoint allows you to create a new campaign and optionally upload XLSX data
        that has been converted to JSON and encoded as base64. The data can be compressed
        to save storage space.
        
        **Features:**
        - Campaign creation with basic information
        - Optional XLSX data upload with compression
        - Billboard association
        - Automatic data validation and processing
        - Smart user assignment based on user role
        
        **XLSX Data:**
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Optional gzip compression with configurable quality
        - Automatic validation of JSON structure
        
        **User Assignment:**
        - **Client Users**: Automatically assigned to their own campaigns
        - **Admin/Staff Users**: Can assign campaigns to specific users via `user_id` parameter
        - **Default Behavior**: If no `user_id` provided, assigns to current user
        """,
        request=CampaignCreateSerializer,
        responses={201: CampaignSerializer},
        examples=[
            OpenApiExample(
                'Create Campaign with XLSX (Client User)',
                value={
                    "name": "Dhaka City Campaign",
                    "description": "Comprehensive campaign for Dhaka city area",
                    "start_date": "2024-01-01T00:00:00Z",
                    "end_date": "2024-12-31T23:59:59Z",
                    "is_active": True,
                    "status": "active",
                    "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "xlsx_compress": True,
                    "xlsx_quality": 85,
                    "billboard_ids": [1, 2, 3]
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Campaign with XLSX (Admin User)',
                value={
                    "name": "Client Campaign",
                    "description": "Campaign assigned to specific client",
                    "start_date": "2024-01-01T00:00:00Z",
                    "end_date": "2024-12-31T23:59:59Z",
                    "is_active": True,
                    "status": "active",
                    "xlsx_base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "xlsx_compress": True,
                    "xlsx_quality": 85,
                    "billboard_ids": [1, 2, 3],
                    "user_id": 5
                },
                request_only=True
            ),
            OpenApiExample(
                'Create Campaign without XLSX',
                value={
                    "name": "Basic Campaign",
                    "description": "Simple campaign without XLSX data",
                    "start_date": "2024-01-01T00:00:00Z",
                    "end_date": "2024-12-31T23:59:59Z",
                    "is_active": True,
                    "status": "under_review",
                    "billboard_ids": [1, 2]
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Update measurement campaign",
        description="""
        Update measurement campaign information with optional XLSX data upload/update.
        
        This endpoint allows you to update campaign information and optionally upload new XLSX data
        or update existing XLSX data. The system automatically detects whether to create new XLSX data
        or update existing data based on whether the campaign already has XLSX data.
        
        **Features:**
        - Campaign information updates
        - Optional XLSX data upload/update with compression
        - Billboard association updates
        - Automatic detection of new vs existing XLSX data
        - Update history tracking for XLSX data
        
        **XLSX Data Handling:**
        - If no existing XLSX data: Creates new XLSX data
        - If existing XLSX data: Updates existing data with history tracking
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Optional gzip compression with configurable quality
        """,
        request=CampaignUpdateSerializer,
        responses={200: CampaignSerializer},
        examples=[
            OpenApiExample(
                'Update Campaign with New XLSX',
                value={
                    "name": "Updated Dhaka Campaign",
                    "description": "Updated campaign description",
                    "start_date": "2024-01-01T00:00:00Z",
                    "end_date": "2024-12-31T23:59:59Z",
                    "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "xlsx_compress": True,
                    "xlsx_quality": 90,
                    "billboard_ids": [1, 2, 3, 4]
                },
                request_only=True
            ),
            OpenApiExample(
                'Update Campaign without XLSX',
                value={
                    "name": "Updated Campaign",
                    "description": "Updated description only",
                    "is_active": False,
                    "billboard_ids": [1, 2]
                },
                request_only=True
            )
        ]
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary="Partial update measurement campaign",
        description="""
        Partially update measurement campaign fields with optional XLSX data upload/update.
        
        This endpoint allows you to update specific campaign fields and optionally upload new XLSX data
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
        request=CampaignPartialUpdateSerializer,
        responses={200: CampaignSerializer},
        examples=[
            OpenApiExample(
                'Partial Update with XLSX',
                value={
                    "name": "Updated Campaign Name",
                    "xlsx_base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIiwgInZhbHVlIjogNDU2fQ==",
                    "xlsx_compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Partial Update without XLSX',
                value={
                    "description": "Updated description only",
                    "is_active": False
                },
                request_only=True
            )
        ]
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
    
    @extend_schema(
        summary="Upload XLSX data to campaign",
        description="""
        Upload XLSX data as base64 encoded JSON with optional compression.
        
        This endpoint allows you to upload Excel data that has been converted to JSON
        and encoded as base64. The data can be compressed to save storage space.
        
        **Features:**
        - Base64 encoded JSON data upload
        - Optional gzip compression
        - Configurable compression quality
        - Automatic data validation
        - Compression statistics
        
        **Data Format:**
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Validates JSON structure before processing
        
        **Compression Options:**
        - Enable/disable compression
        - Quality setting (1-100, higher = better compression)
        - Automatic compression ratio calculation
        """,
        request=CampaignXlsxUploadSerializer,
        responses={
            200: CampaignXlsxResponseSerializer,
            400: {"description": "Invalid data or validation error"},
            404: {"description": "Campaign not found"},
            401: {"description": "Authentication required"}
        },
        examples=[
            OpenApiExample(
                'Upload with Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "compress": True,
                    "quality": 85
                },
                request_only=True
            ),
            OpenApiExample(
                'Upload without Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIkV4YW1wbGUgRGF0YSIsICJ2YWx1ZSI6IDEyM30=",
                    "compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Success Response',
                value={
                    "success": True,
                    "message": "XLSX data uploaded successfully",
                    "compression_info": {
                        "compressed": True,
                        "original_size": 1024,
                        "compressed_size": 512,
                        "compression_ratio": 50.0,
                        "quality": 85,
                        "compression_type": "gzip"
                    },
                    "data_size": {
                        "original_bytes": 1024,
                        "compressed_bytes": 512,
                        "savings_percentage": 50.0
                    },
                    "upload_info": {
                        "uploaded_at": "2024-01-15T10:30:00Z",
                        "data_type": "xlsx_json"
                    }
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['post'], url_path='upload-xlsx')
    def upload_xlsx(self, request, pk=None):
        """Upload XLSX data to a specific campaign"""
        try:
            # Get the campaign
            campaign = self.get_object()
            
            # Validate request data
            serializer = CampaignXlsxUploadSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'success': False,
                        'message': 'Invalid data provided',
                        'errors': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Extract validated data
            base64_data = serializer.validated_data['base64_data']
            compress = serializer.validated_data.get('compress', True)
            quality = serializer.validated_data.get('quality', 85)
            
            # Upload the data using the model method
            result = campaign.upload_xlsx_data(base64_data, compress, quality)
            
            # Prepare response
            response_data = {
                'success': True,
                'message': 'XLSX data uploaded successfully',
                'compression_info': result.get('compression_info'),
                'upload_info': result.get('upload_info')
            }
            
            # Add data size information
            if result.get('compression_info'):
                comp_info = result['compression_info']
                if comp_info.get('compressed'):
                    response_data['data_size'] = {
                        'original_bytes': comp_info['original_size'],
                        'compressed_bytes': comp_info['compressed_size'],
                        'savings_percentage': comp_info['compression_ratio']
                    }
                else:
                    response_data['data_size'] = {
                        'original_bytes': comp_info['original_size'],
                        'compressed_bytes': None,
                        'savings_percentage': None
                    }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {
                    'success': False,
                    'message': str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'message': f'An error occurred: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @extend_schema(
        summary="Update XLSX data in campaign",
        description="""
        Update existing XLSX data with new base64 encoded JSON and compression.
        
        This endpoint allows you to replace the existing XLSX data in a campaign
        with new data that has been converted to JSON and encoded as base64.
        The data can be compressed to save storage space.
        
        **Features:**
        - Replace existing XLSX data with new base64 encoded JSON
        - Optional gzip compression with configurable quality
        - Automatic data validation
        - Update history tracking
        - Compression statistics comparison
        
        **Data Format:**
        - Accepts base64 encoded JSON data
        - Supports data URL format: `data:application/json;base64,<data>`
        - Validates JSON structure before processing
        
        **Update Features:**
        - Tracks update history and count
        - Preserves previous compression information
        - Updates timestamps for tracking
        """,
        request=CampaignXlsxUpdateSerializer,
        responses={
            200: CampaignXlsxResponseSerializer,
            400: {"description": "Invalid data or validation error"},
            404: {"description": "Campaign not found or no existing data"},
            401: {"description": "Authentication required"}
        },
        examples=[
            OpenApiExample(
                'Update with Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "compress": True,
                    "quality": 90
                },
                request_only=True
            ),
            OpenApiExample(
                'Update without Compression',
                value={
                    "base64_data": "eyJuYW1lIjogIk5ldyBFeGFtcGxlIERhdGEiLCAidmFsdWUiOiA0NTZ9",
                    "compress": False
                },
                request_only=True
            ),
            OpenApiExample(
                'Success Response',
                value={
                    "success": True,
                    "message": "XLSX data updated successfully",
                    "compression_info": {
                        "compressed": True,
                        "original_size": 2048,
                        "compressed_size": 1024,
                        "compression_ratio": 50.0,
                        "quality": 90,
                        "compression_type": "gzip"
                    },
                    "data_size": {
                        "original_bytes": 2048,
                        "compressed_bytes": 1024,
                        "savings_percentage": 50.0
                    },
                    "upload_info": {
                        "uploaded_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-01-15T11:45:00Z",
                        "data_type": "xlsx_json",
                        "is_update": True
                    },
                    "update_history": {
                        "update_count": 2,
                        "previous_compression_info": {
                            "compressed": True,
                            "original_size": 1024,
                            "compressed_size": 512,
                            "compression_ratio": 50.0
                        }
                    }
                },
                response_only=True
            )
        ]
    )
    @action(detail=True, methods=['put'], url_path='update-xlsx')
    def update_xlsx(self, request, pk=None):
        """Update XLSX data in a specific campaign"""
        try:
            # Get the campaign
            campaign = self.get_object()
            
            # Check if campaign has existing XLSX data
            if not campaign.xlsx_data:
                return Response(
                    {
                        'success': False,
                        'message': 'No existing XLSX data found. Use upload-xlsx endpoint to create new data.'
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Validate request data
            serializer = CampaignXlsxUpdateSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'success': False,
                        'message': 'Invalid data provided',
                        'errors': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Extract validated data
            base64_data = serializer.validated_data['base64_data']
            compress = serializer.validated_data.get('compress', True)
            quality = serializer.validated_data.get('quality', 85)
            
            # Update the data using the model method
            result = campaign.update_xlsx_data(base64_data, compress, quality)
            
            # Prepare response
            response_data = {
                'success': True,
                'message': 'XLSX data updated successfully',
                'compression_info': result.get('compression_info'),
                'upload_info': result.get('upload_info'),
                'update_history': result.get('update_history')
            }
            
            # Add data size information
            if result.get('compression_info'):
                comp_info = result['compression_info']
                if comp_info.get('compressed'):
                    response_data['data_size'] = {
                        'original_bytes': comp_info['original_size'],
                        'compressed_bytes': comp_info['compressed_size'],
                        'savings_percentage': comp_info['compression_ratio']
                    }
                else:
                    response_data['data_size'] = {
                        'original_bytes': comp_info['original_size'],
                        'compressed_bytes': None,
                        'savings_percentage': None
                    }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {
                    'success': False,
                    'message': str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'message': f'An error occurred: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @extend_schema(
        summary="Get XLSX data from campaign",
        description="""
        Retrieve XLSX data from a campaign with optional decompression.
        
        This endpoint allows you to retrieve the stored XLSX data from a campaign.
        If the data was compressed during upload, it will be automatically decompressed.
        
        **Features:**
        - Automatic decompression of compressed data
        - Raw data access option
        - Compression information retrieval
        - Data validation and error handling
        """,
        parameters=[
            OpenApiParameter(
                name='decompress',
                type=bool,
                description='Whether to decompress the data (default: true)',
                required=False
            ),
            OpenApiParameter(
                name='include_metadata',
                type=bool,
                description='Whether to include compression metadata (default: false)',
                required=False
            )
        ],
        responses={
            200: {"description": "XLSX data retrieved successfully"},
            404: {"description": "Campaign not found or no data available"},
            401: {"description": "Authentication required"}
        }
    )
    @action(detail=True, methods=['get'], url_path='xlsx-data')
    def get_xlsx_data(self, request, pk=None):
        """Get XLSX data from a specific campaign"""
        try:
            # Get the campaign
            campaign = self.get_object()
            
            # Get query parameters
            decompress = request.query_params.get('decompress', 'true').lower() == 'true'
            include_metadata = request.query_params.get('include_metadata', 'false').lower() == 'true'
            
            # Get the data
            data = campaign.get_xlsx_data(decompress=decompress)
            
            if data is None:
                return Response(
                    {
                        'success': False,
                        'message': 'No XLSX data available for this campaign'
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Prepare response
            response_data = {
                'success': True,
                'message': 'XLSX data retrieved successfully',
                'data': data
            }
            
            # Include metadata if requested
            if include_metadata:
                response_data['metadata'] = {
                    'compression_info': campaign.get_compression_info(),
                    'upload_info': campaign.xlsx_data.get('upload_info') if campaign.xlsx_data else None
                }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {
                    'success': False,
                    'message': str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'message': f'An error occurred: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @extend_schema(
        summary="Clear XLSX data from campaign",
        description="""
        Remove all XLSX data from a campaign.
        
        This endpoint allows you to clear the stored XLSX data from a campaign.
        This action cannot be undone.
        """,
        responses={
            200: {"description": "XLSX data cleared successfully"},
            404: {"description": "Campaign not found"},
            401: {"description": "Authentication required"}
        }
    )
    @action(detail=True, methods=['delete'], url_path='clear-xlsx')
    def clear_xlsx_data(self, request, pk=None):
        """Clear XLSX data from a specific campaign"""
        try:
            # Get the campaign
            campaign = self.get_object()
            
            # Clear the data
            campaign.clear_xlsx_data()
            
            return Response(
                {
                    'success': True,
                    'message': 'XLSX data cleared successfully'
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'message': f'An error occurred: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )