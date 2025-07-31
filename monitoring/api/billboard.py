from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta

from monitoring.models import Billboard
from monitoring.serializers_all import (
    BillboardSerializer, BillboardListSerializer, BillboardDetailSerializer,
    BillboardStatusSerializer, BillboardConditionSerializer, BillboardActiveSerializer,
    BillboardAddConditionSerializer, BillboardRemoveConditionSerializer, BillboardSetConditionsSerializer,
    BillboardAddImageSerializer, BillboardRemoveImageSerializer, BillboardSetPrimaryImageSerializer,
    BillboardFilterSerializer, BillboardSearchSerializer, BillboardCreateSerializer,
    BillboardUpdateSerializer, BillboardPartialUpdateSerializer
)


class BillboardViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing billboards in monitoring
    """
    queryset = Billboard.objects.all()
    serializer_class = BillboardSerializer
    filter_backends = (filters.DjangoFilterBackend,)
    filterset_fields = ['is_active', 'location_type', 'structure_type']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return BillboardCreateSerializer
        elif self.action == 'update':
            return BillboardUpdateSerializer
        elif self.action == 'partial_update':
            return BillboardPartialUpdateSerializer
        elif self.action == 'list':
            return BillboardListSerializer
        elif self.action == 'retrieve':
            return BillboardDetailSerializer
        elif self.action == 'update_status':
            return BillboardStatusSerializer
        elif self.action == 'update_condition':
            return BillboardConditionSerializer
        elif self.action == 'toggle_active':
            return BillboardActiveSerializer
        elif self.action == 'add_condition':
            return BillboardAddConditionSerializer
        elif self.action == 'remove_condition':
            return BillboardRemoveConditionSerializer
        elif self.action == 'set_conditions':
            return BillboardSetConditionsSerializer
        elif self.action == 'add_image':
            return BillboardAddImageSerializer
        elif self.action == 'remove_image':
            return BillboardRemoveImageSerializer
        elif self.action == 'set_primary_image':
            return BillboardSetPrimaryImageSerializer
        return BillboardSerializer
    
    def get_queryset(self):
        queryset = Billboard.objects.all()
        
        # Apply filters
        name = self.request.query_params.get('name')
        is_active = self.request.query_params.get('is_active')
        condition = self.request.query_params.get('condition')
        location_type = self.request.query_params.get('location_type')
        structure_type = self.request.query_params.get('structure_type')
        user = self.request.query_params.get('user')
        created_by = self.request.query_params.get('created_by')
        search = self.request.query_params.get('search')
        
        if name:
            queryset = queryset.filter(name__icontains=name)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        if condition:
            # Search for condition in comma-separated field
            queryset = queryset.filter(condition__icontains=condition)
        if location_type:
            queryset = queryset.filter(location_type=location_type)
        if structure_type:
            queryset = queryset.filter(structure_type=structure_type)
        if user:
            queryset = queryset.filter(user_id=user)
        if created_by:
            queryset = queryset.filter(created_by_id=created_by)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(address__icontains=search) |
                Q(facing_info__icontains=search)
            )
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Create a new billboard with optional image compression"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        billboard = serializer.save()
        
        # Return detailed response with compression stats if images were processed
        if billboard.images:
            response_serializer = BillboardDetailSerializer(billboard)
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
            response_serializer = BillboardDetailSerializer(billboard)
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
        summary="Update billboard status",
        request=BillboardStatusSerializer,
    )
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update billboard active status and condition"""
        billboard = self.get_object()
        serializer = self.get_serializer(billboard, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    @extend_schema(
        summary="Update billboard condition",
        request=BillboardConditionSerializer,
    )
    @action(detail=True, methods=['patch'])
    def update_condition(self, request, pk=None):
        """Update billboard condition"""
        billboard = self.get_object()
        serializer = self.get_serializer(billboard, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    @extend_schema(
        summary="Add condition to billboard",
        request=BillboardAddConditionSerializer,
    )
    @action(detail=True, methods=['post'])
    def add_condition(self, request, pk=None):
        """Add a condition to the billboard"""
        billboard = self.get_object()
        serializer = BillboardAddConditionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        condition = serializer.validated_data['condition']
        new_conditions = billboard.add_condition(condition)
        
        return Response({
            'message': f'Condition "{condition}" added successfully',
            'conditions': new_conditions,
            'conditions_list': billboard.conditions_list
        })
    
    @extend_schema(
        summary="Remove condition from billboard",
        request=BillboardRemoveConditionSerializer,
    )
    @action(detail=True, methods=['post'])
    def remove_condition(self, request, pk=None):
        """Remove a condition from the billboard"""
        billboard = self.get_object()
        serializer = BillboardRemoveConditionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        condition = serializer.validated_data['condition']
        new_conditions = billboard.remove_condition(condition)
        
        return Response({
            'message': f'Condition "{condition}" removed successfully',
            'conditions': new_conditions,
            'conditions_list': billboard.conditions_list
        })
    
    @extend_schema(
        summary="Set multiple conditions for billboard",
        request=BillboardSetConditionsSerializer,
    )
    @action(detail=True, methods=['post'])
    def set_conditions(self, request, pk=None):
        """Set multiple conditions for the billboard"""
        billboard = self.get_object()
        serializer = BillboardSetConditionsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        conditions = serializer.validated_data['conditions']
        new_conditions = billboard.set_conditions(conditions)
        
        return Response({
            'message': 'Conditions set successfully',
            'conditions': new_conditions,
            'conditions_list': billboard.conditions_list
        })
    
    @extend_schema(
        summary="Clear all conditions",
    )
    @action(detail=True, methods=['post'])
    def clear_conditions(self, request, pk=None):
        """Clear all conditions and set to default"""
        billboard = self.get_object()
        new_conditions = billboard.clear_conditions()
        
        return Response({
            'message': 'All conditions cleared successfully',
            'conditions': new_conditions,
            'conditions_list': billboard.conditions_list
        })
    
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
        summary="Toggle billboard active status",
        request=BillboardActiveSerializer,
    )
    @action(detail=True, methods=['patch'])
    def toggle_active(self, request, pk=None):
        """Toggle billboard active status"""
        billboard = self.get_object()
        billboard.is_active = not billboard.is_active
        billboard.save()
        return Response({'is_active': billboard.is_active})
    
    @extend_schema(
        summary="Get billboard statistics",
        parameters=[
            OpenApiParameter(name='days', type=int, description='Number of days to look back', default=30),
        ]
    )
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get billboard statistics"""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Get condition statistics (parse comma-separated values)
        all_conditions = []
        for billboard in Billboard.objects.all():
            all_conditions.extend(billboard.conditions_list)
        
        condition_counts = {}
        for condition in all_conditions:
            condition_counts[condition] = condition_counts.get(condition, 0) + 1
        
        # Get location type statistics
        location_stats = Billboard.objects.values('location_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Get structure type statistics
        structure_stats = Billboard.objects.values('structure_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Get active vs inactive count
        active_count = Billboard.objects.filter(is_active=True).count()
        inactive_count = Billboard.objects.filter(is_active=False).count()
        
        # Get recently created billboards
        recent_billboards = Billboard.objects.filter(
            created_at__gte=start_date
        ).count()
        
        return Response({
            'condition_stats': condition_counts,
            'location_stats': location_stats,
            'structure_stats': structure_stats,
            'active_count': active_count,
            'inactive_count': inactive_count,
            'total_billboards': Billboard.objects.count(),
            'recent_billboards': recent_billboards,
        })
    
    @extend_schema(
        summary="Get billboards by condition",
        parameters=[
            OpenApiParameter(name='condition', type=str, description='Filter by condition'),
        ]
    )
    @action(detail=False, methods=['get'])
    def by_condition(self, request):
        """Get billboards grouped by condition"""
        condition = request.query_params.get('condition')
        
        if condition:
            billboards = Billboard.objects.filter(condition__icontains=condition)
        else:
            billboards = Billboard.objects.all()
        
        serializer = BillboardListSerializer(billboards, many=True)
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
            billboards = Billboard.objects.filter(location_type=location_type)
        else:
            billboards = Billboard.objects.all()
        
        serializer = BillboardListSerializer(billboards, many=True)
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
            billboards = Billboard.objects.filter(structure_type=structure_type)
        else:
            billboards = Billboard.objects.all()
        
        serializer = BillboardListSerializer(billboards, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Get active billboards",
    )
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active billboards"""
        billboards = Billboard.objects.filter(is_active=True)
        serializer = BillboardListSerializer(billboards, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Get inactive billboards",
    )
    @action(detail=False, methods=['get'])
    def inactive(self, request):
        """Get all inactive billboards"""
        billboards = Billboard.objects.filter(is_active=False)
        serializer = BillboardListSerializer(billboards, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Get billboards needing maintenance",
    )
    @action(detail=False, methods=['get'])
    def maintenance_needed(self, request):
        """Get billboards that need maintenance"""
        billboards = Billboard.objects.filter(
            Q(condition__icontains='damaged') | 
            Q(condition__icontains='poor') | 
            Q(condition__icontains='maintenance')
        )
        serializer = BillboardListSerializer(billboards, many=True)
        return Response(serializer.data)
