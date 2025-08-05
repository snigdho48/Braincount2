from rest_framework import viewsets, status
from rest_framework.response import Response
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from django.db.models import Q
from django.utils import timezone

from monitoring.models import Billboard
from monitoring.serializers_all import (
    MonitoringBillboardSerializer, MonitoringBillboardListSerializer, MonitoringBillboardDetailSerializer,
    MonitoringBillboardCreateSerializer, MonitoringBillboardUpdateSerializer, MonitoringBillboardPartialUpdateSerializer
)


@extend_schema(
    tags=['Monitoring-Billboards'],
    summary="Billboard Management",
    description="""
    **Simple Billboard Management API**
    
    This API provides basic CRUD operations for managing billboards.
    
    **Features:**
    - Create new billboards with image support
    - Retrieve billboard details and lists
    - Update billboard information
    - Delete billboards
    
    **Supported Operations:**
    - `GET /api/billboards/` - List all billboards
    - `GET /api/billboards/{id}/` - Get specific billboard details
    - `POST /api/billboards/` - Create new billboard
    - `PATCH /api/billboards/{id}/` - Update billboard (partial)
    - `DELETE /api/billboards/{id}/` - Delete billboard
    
    **Image Support:**
    - Base64 encoded images
    - Automatic compression
    - Multiple images per billboard
    - Primary image designation
    """
)
class BillboardViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing billboards with basic CRUD operations
    """
    queryset = Billboard.objects.all()
    serializer_class = MonitoringBillboardSerializer
    filter_backends = (filters.DjangoFilterBackend,)
    filterset_fields = ['is_active', 'location_type', 'structure_type', 'face']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return MonitoringBillboardCreateSerializer
        elif self.action == 'update':
            return MonitoringBillboardUpdateSerializer
        elif self.action == 'partial_update':
            return MonitoringBillboardPartialUpdateSerializer
        elif self.action == 'list':
            return MonitoringBillboardListSerializer
        elif self.action == 'retrieve':
            return MonitoringBillboardDetailSerializer
        return MonitoringBillboardSerializer
    
    def get_queryset(self):
        queryset = Billboard.objects.all()
        
        # Apply filters
        name = self.request.query_params.get('name')
        is_active = self.request.query_params.get('is_active')
        location_type = self.request.query_params.get('location_type')
        structure_type = self.request.query_params.get('structure_type')
        face = self.request.query_params.get('face')
        search = self.request.query_params.get('search')
        
        if name:
            queryset = queryset.filter(name__icontains=name)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        if location_type:
            queryset = queryset.filter(location_type=location_type)
        if structure_type:
            queryset = queryset.filter(structure_type=structure_type)
        if face:
            queryset = queryset.filter(face=face)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(address__icontains=search) |
                Q(facing_info__icontains=search)
            )
        
        return queryset

    @extend_schema(
        summary="List billboards",
        description="Get a paginated list of all billboards with basic information including latitude and longitude",
        parameters=[
            OpenApiParameter(name='name', type=str, description='Filter by billboard name'),
            OpenApiParameter(name='is_active', type=bool, description='Filter by active status'),
            OpenApiParameter(name='location_type', type=str, description='Filter by location type'),
            OpenApiParameter(name='structure_type', type=str, description='Filter by structure type'),
            OpenApiParameter(name='face', type=int, description='Filter by face number (1-4)'),
            OpenApiParameter(name='search', type=str, description='Search in name, address, or facing info'),
            OpenApiParameter(name='page', type=int, description='Page number'),
            OpenApiParameter(name='page_size', type=int, description='Number of results per page'),
        ],
        responses={200: MonitoringBillboardListSerializer(many=True)},
        examples=[
            OpenApiExample(
                'Success Response',
                value={
                    "count": 10,
                    "next": "http://api.example.com/api/billboards/?page=2",
                    "previous": None,
                    "results": [
                        {
                            "id": 1,
                            "name": "Downtown Billboard 1",
                            "is_active": True,
                            "latitude": "23.7937",
                            "longitude": "90.4066",
                            "address": "Dhaka, Bangladesh",
                            "location_type": "urban",
                            "structure_type": "freestanding",
                            "created_at": "2024-01-15T10:30:00Z"
                        }
                    ]
                }
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Get billboard details",
        description="Get detailed information about a specific billboard including all fields and images",
        responses={200: MonitoringBillboardDetailSerializer},
        examples=[
            OpenApiExample(
                'Success Response',
                value={
                    "id": 1,
                    "name": "Downtown Monitoring Billboard 1",
                    "is_active": True,
                    "condition": "good,maintenance",
                    "height_from_ground": "10.5",
                    "panel_height": "5.0",
                    "panel_width": "3.0",
                    "angle": "90.0",
                    "radius": "100.0",
                    "location_type": "urban",
                    "traffic_direction": "north",
                    "face": 1,
                    "facing_info": "Facing north towards main road",
                    "obstruction_info": "No obstructions",
                    "angle_to_road": "0.0",
                    "road_bearing": "0.0",
                    "road_width": "20.0",
                    "parallel_to_road_elevation": "0.0",
                    "structure_type": "freestanding",
                    "type": "LED",
                    "screen_resolution": "1920x1080",
                    "has_sound": False,
                    "has_night_light": True,
                    "has_spot_light": False,
                    "has_back_light": True,
                    "opt_hour_info": "24/7 operation",
                    "distance_of_closest_neighbor": "50.0",
                    "total_neighbors": 5,
                    "observation_zone_info": "Clear visibility zone",
                    "visible_zone_info": "High visibility area",
                    "latitude": "23.7937",
                    "longitude": "90.4066",
                    "address": "Dhaka, Bangladesh",
                    "panel_area": "15.0",
                    "visibility_zone_area": "31415.93",
                    "image_count": 1,
                    "conditions_list": ["good", "maintenance"],
                    "primary_condition": "good",
                    "status_summary": "good,maintenance",
                    "images": [
                        {
                            "data": "data:image/jpeg;base64,/9j/4AAQ...",
                            "caption": "Front view",
                            "is_primary": True,
                            "type": "jpeg"
                        }
                    ],
                    "created_at": "2024-01-15T10:30:00Z",
                    "updated_at": "2024-01-15T10:30:00Z"
                }
            )
        ]
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary="Create new billboard",
        description="Create a new billboard with optional image compression and processing",
        request=MonitoringBillboardCreateSerializer,
        responses={201: MonitoringBillboardDetailSerializer},
        examples=[
            OpenApiExample(
                'Create Request',
                value={
                    "name": "New Monitoring Billboard",
                    "is_active": True,
                    "condition": "good",
                    "height_from_ground": "10.5",
                    "panel_height": "5.0",
                    "panel_width": "3.0",
                    "angle": "90.0",
                    "radius": "100.0",
                    "location_type": "urban",
                    "traffic_direction": "north",
                    "face": 1,
                    "facing_info": "Facing north towards main road",
                    "obstruction_info": "No obstructions",
                    "angle_to_road": "0.0",
                    "road_bearing": "0.0",
                    "road_width": "20.0",
                    "parallel_to_road_elevation": "0.0",
                    "structure_type": "freestanding",
                    "type": "LED",
                    "screen_resolution": "1920x1080",
                    "has_sound": False,
                    "has_night_light": True,
                    "has_spot_light": False,
                    "has_back_light": True,
                    "opt_hour_info": "24/7 operation",
                    "distance_of_closest_neighbor": "50.0",
                    "total_neighbors": 5,
                    "observation_zone_info": "Clear visibility zone",
                    "visible_zone_info": "High visibility area",
                    "latitude": "23.7937",
                    "longitude": "90.4066",
                    "address": "Dhaka, Bangladesh",
                    "images": [
                        {
                            "data": "data:image/jpeg;base64,/9j/4AAQ...",
                            "caption": "Front view",
                            "is_primary": True,
                            "type": "jpeg",
                            "compress": True,
                            "quality": 85
                        }
                    ]
                }
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary="Update billboard",
        description="Update billboard with image compression support",
        request=MonitoringBillboardUpdateSerializer,
        responses={200: MonitoringBillboardDetailSerializer},
        examples=[
            OpenApiExample(
                'Update Request',
                value={
                    "name": "Updated Monitoring Billboard Name",
                    "is_active": False,
                    "condition": "maintenance,damaged",
                    "height_from_ground": "12.0",
                    "panel_height": "6.0",
                    "panel_width": "4.0",
                    "angle": "95.0",
                    "radius": "120.0",
                    "face": 1,
                    "location_type": "urban",
                    "traffic_direction": "north",
                    "facing_info": "Updated facing information",
                    "obstruction_info": "Updated obstruction info",
                    "angle_to_road": "5.0",
                    "road_bearing": "5.0",
                    "road_width": "25.0",
                    "parallel_to_road_elevation": "2.0",
                    "structure_type": "freestanding",
                    "type": "LED",
                    "screen_resolution": "2560x1440",
                    "has_sound": True,
                    "has_night_light": True,
                    "has_spot_light": True,
                    "has_back_light": True,
                    "opt_hour_info": "Updated operating hours",
                    "distance_of_closest_neighbor": "60.0",
                    "total_neighbors": 6,
                    "observation_zone_info": "Updated observation zone",
                    "visible_zone_info": "Updated visibility zone",
                    "latitude": "23.7940",
                    "longitude": "90.4070",
                    "address": "Updated address"
                }
            )
        ]
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary="Partial update billboard",
        description="Partially update billboard fields",
        request=MonitoringBillboardPartialUpdateSerializer,
        responses={200: MonitoringBillboardDetailSerializer},
        examples=[
            OpenApiExample(
                'Partial Update Request',
                value={
                    "name": "Updated Monitoring Billboard Name",
                    "is_active": False,
                    "condition": "maintenance",
                    "screen_resolution": "1920x1080",
                    "has_sound": True,
                    "opt_hour_info": "Updated operating hours",
                    "address": "Updated address"
                }
            )
        ]
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @extend_schema(
        summary="Delete billboard",
        description="Delete a billboard permanently",
        responses={
            204: {"description": "Billboard deleted successfully"},
            404: {"description": "Billboard not found"}
        }
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
