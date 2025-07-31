from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from django.utils import timezone
from datetime import datetime
from drf_spectacular.utils import extend_schema, OpenApiParameter

from measurement.models import Billboard
from measurement.serializers_all.billboard import (
    BillboardSerializer, BillboardListSerializer, BillboardCreateSerializer,
    BillboardUpdateSerializer, BillboardPartialUpdateSerializer, BillboardFilterSerializer,
    BillboardAddImageSerializer, BillboardRemoveImageSerializer, BillboardSetPrimaryImageSerializer
)
from shared.pagination import CustomPageNumberPagination


class BillboardViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Billboard CRUD operations with filtering and search
    """
    queryset = Billboard.objects.all()
    serializer_class = BillboardSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'location_type', 'structure_type', 'traffic_direction', 'is_active',
        'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light'
    ]
    search_fields = ['name', 'address', 'facing_info', 'obstruction_info']
    ordering_fields = [
        'name', 'created_at', 'updated_at', 'height_from_ground', 
        'panel_height', 'panel_width', 'angle', 'radius'
    ]
    ordering = ['-created_at']

    def get_serializer_class(self):
        """Return appropriate serializer class based on action"""
        if self.action == 'list':
            return BillboardListSerializer
        elif self.action == 'create':
            return BillboardCreateSerializer
        elif self.action == 'update':
            return BillboardUpdateSerializer
        elif self.action == 'partial_update':
            return BillboardPartialUpdateSerializer
        elif self.action == 'add_image':
            return BillboardAddImageSerializer
        elif self.action == 'remove_image':
            return BillboardRemoveImageSerializer
        elif self.action == 'set_primary_image':
            return BillboardSetPrimaryImageSerializer
        return BillboardSerializer

    def get_queryset(self):
        """Custom queryset with filtering and user-based access control"""
        # Start with base queryset
        queryset = Billboard.objects.select_related('user', 'created_by', 'last_updated_by')
        
        # Apply user-based filtering
        user = self.request.user
        if user.is_authenticated:
            # Check if user is admin (superuser or staff)
            if user.is_superuser or user.is_staff:
                # Admin can see all billboards
                pass
            else:
                # Regular users can only see their own billboards
                queryset = queryset.filter(user=user)
        
        # Apply custom filters
        filter_serializer = BillboardFilterSerializer(data=self.request.query_params)
        if filter_serializer.is_valid():
            filters = filter_serializer.validated_data
            
            # Name filter (case-insensitive)
            if filters.get('name'):
                queryset = queryset.filter(name__icontains=filters['name'])
            
            # Location type filter
            if filters.get('location_type'):
                queryset = queryset.filter(location_type=filters['location_type'])
            
            # Structure type filter
            if filters.get('structure_type'):
                queryset = queryset.filter(structure_type=filters['structure_type'])
            
            # Traffic direction filter
            if filters.get('traffic_direction'):
                queryset = queryset.filter(traffic_direction=filters['traffic_direction'])
            
            # Active status filter
            if filters.get('is_active') is not None:
                queryset = queryset.filter(is_active=filters['is_active'])
            
            # Lighting features filters
            if filters.get('has_sound') is not None:
                queryset = queryset.filter(has_sound=filters['has_sound'])
            if filters.get('has_night_light') is not None:
                queryset = queryset.filter(has_night_light=filters['has_night_light'])
            if filters.get('has_spot_light') is not None:
                queryset = queryset.filter(has_spot_light=filters['has_spot_light'])
            if filters.get('has_back_light') is not None:
                queryset = queryset.filter(has_back_light=filters['has_back_light'])
            
            # Date range filters
            if filters.get('created_after'):
                queryset = queryset.filter(created_at__gte=filters['created_after'])
            if filters.get('created_before'):
                queryset = queryset.filter(created_at__lte=filters['created_before'])
        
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
    
    def create(self, request, *args, **kwargs):
        """Create a new billboard with optional image compression"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        billboard = serializer.save()
        
        # Return detailed response with compression stats if images were processed
        if billboard.images:
            response_serializer = BillboardSerializer(billboard)
            response_data = response_serializer.data
            
            # Add compression stats
            compressed_images = [img for img in billboard.images if img.get('compressed', False)]
            if compressed_images:
                total_compressed_size = sum(len(img['data']) for img in compressed_images)
                response_data['compression_stats'] = {
                    'total_images': len(billboard.images),
                    'compressed_images': len(compressed_images),
                    'compressed_size': total_compressed_size,
                    'message': f'Created billboard with {len(billboard.images)} images'
                }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
        
        return super().create(request, *args, **kwargs)
    
    def update(self, request, *args, **kwargs):
        """Update billboard with image compression support"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        billboard = serializer.save()
        
        # Return detailed response with compression stats if images were processed
        if billboard.images and 'images' in request.data:
            response_serializer = BillboardSerializer(billboard)
            response_data = response_serializer.data
            
            # Add compression stats
            compressed_images = [img for img in billboard.images if img.get('compressed', False)]
            if compressed_images:
                total_compressed_size = sum(len(img['data']) for img in compressed_images)
                response_data['compression_stats'] = {
                    'total_images': len(billboard.images),
                    'compressed_images': len(compressed_images),
                    'compressed_size': total_compressed_size,
                    'message': f'Updated billboard with {len(billboard.images)} images'
                }
            
            return Response(response_data)
        
        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        """Partial update billboard with image compression support"""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    @extend_schema(
        summary="Get active billboards",
        description="Retrieve all active billboards"
    )
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active billboards"""
        queryset = self.get_queryset().filter(is_active=True)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BillboardListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = BillboardListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get inactive billboards",
        description="Retrieve all inactive billboards"
    )
    @action(detail=False, methods=['get'])
    def inactive(self, request):
        """Get all inactive billboards"""
        queryset = self.get_queryset().filter(is_active=False)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BillboardListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = BillboardListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get billboards by location type",
        parameters=[
            OpenApiParameter(name='location_type', type=str, description='Filter by location type'),
        ]
    )
    @action(detail=False, methods=['get'])
    def by_location_type(self, request):
        """Get billboards grouped by location type"""
        location_type = request.query_params.get('location_type')
        
        if location_type:
            queryset = self.get_queryset().filter(location_type=location_type)
        else:
            queryset = self.get_queryset()
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BillboardListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = BillboardListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Get billboards by structure type",
        parameters=[
            OpenApiParameter(name='structure_type', type=str, description='Filter by structure type'),
        ]
    )
    @action(detail=False, methods=['get'])
    def by_structure_type(self, request):
        """Get billboards grouped by structure type"""
        structure_type = request.query_params.get('structure_type')
        
        if structure_type:
            queryset = self.get_queryset().filter(structure_type=structure_type)
        else:
            queryset = self.get_queryset()
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BillboardListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = BillboardListSerializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        summary="Toggle billboard active status",
        description="Toggle the active status of a billboard"
    )
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle billboard active status"""
        billboard = self.get_object()
        billboard.is_active = not billboard.is_active
        billboard.last_updated_by = request.user
        billboard.save()
        return Response({'is_active': billboard.is_active})

    @extend_schema(
        summary="Add compressed base64 image to billboard",
        request=BillboardAddImageSerializer,
    )
    @action(detail=True, methods=['post'])
    def add_image(self, request, pk=None):
        """Add a compressed base64 encoded image to the billboard"""
        billboard = self.get_object()
        serializer = BillboardAddImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        image_data = serializer.validated_data['image_data']
        caption = serializer.validated_data.get('caption', '')
        is_primary = serializer.validated_data.get('is_primary', False)
        image_type = serializer.validated_data.get('image_type', 'jpeg')
        compress = serializer.validated_data.get('compress', True)
        quality = serializer.validated_data.get('quality', 85)
        max_width = serializer.validated_data.get('max_width', 1920)
        max_height = serializer.validated_data.get('max_height', 1080)
        
        try:
            # Use custom compression with specified parameters
            if compress:
                compressed_data = Billboard.compress_image_base64(
                    image_data, 
                    quality=quality, 
                    max_size=(max_width, max_height)
                )
                original_size = len(image_data)
                compressed_size = len(compressed_data)
                compression_ratio = (1 - compressed_size / original_size) * 100
                
                new_image = billboard.add_image(
                    compressed_data, 
                    caption, 
                    is_primary, 
                    image_type, 
                    compress=False  # Already compressed
                )
                
                return Response({
                    'message': 'Image compressed and added successfully',
                    'image_index': len(billboard.images) - 1,
                    'image_count': billboard.image_count,
                    'compression_stats': {
                        'original_size': original_size,
                        'compressed_size': compressed_size,
                        'compression_ratio': round(compression_ratio, 1),
                        'quality': quality,
                        'max_dimensions': f"{max_width}x{max_height}"
                    }
                })
            else:
                new_image = billboard.add_image(
                    image_data, 
                    caption, 
                    is_primary, 
                    image_type, 
                    compress=False
                )
                return Response({
                    'message': 'Image added successfully (no compression)',
                    'image_index': len(billboard.images) - 1,
                    'image_count': billboard.image_count
                })
                
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Remove image from billboard",
        request=BillboardRemoveImageSerializer,
    )
    @action(detail=True, methods=['post'])
    def remove_image(self, request, pk=None):
        """Remove an image from the billboard"""
        billboard = self.get_object()
        serializer = BillboardRemoveImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        image_index = serializer.validated_data['image_index']
        removed_image = billboard.remove_image(image_index)
        
        if removed_image:
            return Response({
                'message': 'Image removed successfully',
                'image_count': billboard.image_count
            })
        else:
            return Response({'error': 'Invalid image index'}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Set primary image",
        request=BillboardSetPrimaryImageSerializer,
    )
    @action(detail=True, methods=['post'])
    def set_primary_image(self, request, pk=None):
        """Set an image as primary"""
        billboard = self.get_object()
        serializer = BillboardSetPrimaryImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        image_index = serializer.validated_data['image_index']
        success = billboard.set_primary_image(image_index)
        
        if success:
            return Response({
                'message': 'Primary image set successfully',
                'primary_image_index': image_index
            })
        else:
            return Response({'error': 'Invalid image index'}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Get image data URL",
        parameters=[
            OpenApiParameter(name='index', type=int, description='Image index (optional)', required=False),
        ]
    )
    @action(detail=True, methods=['get'])
    def get_image(self, request, pk=None):
        """Get image as data URL for display"""
        billboard = self.get_object()
        image_index = request.query_params.get('index')
        
        if image_index is not None:
            try:
                image_index = int(image_index)
                data_url = billboard.get_image_data_url(image_index)
                if data_url:
                    return Response({'data_url': data_url})
                else:
                    return Response({'error': 'Invalid image index'}, status=status.HTTP_400_BAD_REQUEST)
            except ValueError:
                return Response({'error': 'Invalid image index'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Return primary image
            data_url = billboard.get_image_data_url()
            if data_url:
                return Response({'data_url': data_url})
            else:
                return Response({'error': 'No images available'}, status=status.HTTP_404_NOT_FOUND)

    @extend_schema(
        summary="Get billboard statistics",
        description="Get comprehensive statistics about billboards"
    )
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get billboard statistics"""
        queryset = self.get_queryset()
        
        total_billboards = queryset.count()
        active_billboards = queryset.filter(is_active=True).count()
        inactive_billboards = queryset.filter(is_active=False).count()
        
        # Location type statistics
        location_stats = queryset.values('location_type').annotate(
            count=Q('id')
        ).order_by('-count')
        
        # Structure type statistics
        structure_stats = queryset.values('structure_type').annotate(
            count=Q('id')
        ).order_by('-count')
        
        # Recent billboards (last 30 days)
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        recent_billboards = queryset.filter(created_at__gte=thirty_days_ago).count()
        
        return Response({
            'total_billboards': total_billboards,
            'active_billboards': active_billboards,
            'inactive_billboards': inactive_billboards,
            'recent_billboards': recent_billboards,
            'location_stats': location_stats,
            'structure_stats': structure_stats,
        })
