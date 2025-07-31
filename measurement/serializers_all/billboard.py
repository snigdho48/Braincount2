from rest_framework import serializers
from measurement.models import Billboard
from authentication.models import CustomUser
from shared.constants import (
    LOCATION_TYPE_CHOICES, TRAFFIC_DIRECTION_CHOICES, STRUCTURE_TYPE_CHOICES,
    MAX_PANEL_HEIGHT, MAX_PANEL_WIDTH, MAX_HEIGHT_FROM_GROUND, MAX_BILLBOARD_IMAGES
)
import base64


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class BillboardSerializer(serializers.ModelSerializer):
    """Main Billboard serializer"""
    user = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    last_updated_by = UserSerializer(read_only=True)
    panel_area = serializers.ReadOnlyField()
    visibility_zone_area = serializers.ReadOnlyField()
    image_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Billboard
        fields = [
            'id', 'user', 'name', 'created_at', 'updated_at', 'is_active',
            'height_from_ground', 'panel_height', 'panel_width',
            'angle', 'radius', 'location_type', 'traffic_direction',
            'facing_info', 'obstruction_info', 'angle_to_road',
            'road_bearing', 'road_width', 'parallel_to_road_elevation',
            'structure_type', 'screen_resolution',
            'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light',
            'opt_hour_info', 'distance_of_closest_neighbor', 'total_neighbors',
            'observation_zone_info', 'visible_zone_info',
            'latitude', 'longitude', 'address',
            'created_by', 'last_updated_by',
            'panel_area', 'visibility_zone_area',
            'images', 'image_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by', 'last_updated_by']
    
    def validate_name(self, value):
        """Validate billboard name uniqueness"""
        if Billboard.objects.filter(name=value).exists():
            raise serializers.ValidationError("A billboard with this name already exists.")
        return value
    
    def validate_panel_height(self, value):
        """Validate panel height"""
        if value <= 0:
            raise serializers.ValidationError("Panel height must be greater than 0.")
        return value
    
    def validate_panel_width(self, value):
        """Validate panel width"""
        if value <= 0:
            raise serializers.ValidationError("Panel width must be greater than 0.")
        return value
    
    def validate_height_from_ground(self, value):
        """Validate height from ground"""
        if value < 0:
            raise serializers.ValidationError("Height from ground cannot be negative.")
        return value
    
    def validate_images(self, value):
        """Validate images JSON field"""
        if not isinstance(value, list):
            raise serializers.ValidationError("Images must be a list.")
        
        if len(value) > MAX_BILLBOARD_IMAGES:
            raise serializers.ValidationError(f"Maximum {MAX_BILLBOARD_IMAGES} images allowed per billboard.")
        
        for image in value:
            if not isinstance(image, dict):
                raise serializers.ValidationError("Each image must be an object.")
            
            # Check for either 'data' (base64) or 'url' (legacy)
            if 'data' not in image and 'url' not in image:
                raise serializers.ValidationError("Image must contain either 'data' (base64) or 'url' field.")
            
            # Validate base64 data if present
            if 'data' in image:
                try:
                    data = image['data']
                    if data.startswith('data:image/'):
                        data = data.split(',')[1]
                    base64.b64decode(data)
                except Exception as e:
                    raise serializers.ValidationError(f"Invalid base64 image data: {str(e)}")
                
                # Set defaults for base64 images
                image.setdefault('type', 'jpeg')
                image.setdefault('caption', '')
                image.setdefault('is_primary', False)
                image.setdefault('compress', True)
                image.setdefault('quality', 85)
            
            # Validate URL if present (legacy support)
            elif 'url' in image:
                if not image.get('url'):
                    raise serializers.ValidationError("Image URL cannot be empty.")
        
        return value
    
    def create(self, validated_data):
        """Create a new billboard with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
            validated_data['last_updated_by'] = request.user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Update billboard with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        return super().update(instance, validated_data)


class BillboardListSerializer(serializers.ModelSerializer):
    """Simplified serializer for billboard lists"""
    user = UserSerializer(read_only=True)
    panel_area = serializers.ReadOnlyField()
    location_type_display = serializers.CharField(source='get_location_type_display', read_only=True)
    structure_type_display = serializers.CharField(source='get_structure_type_display', read_only=True)
    
    class Meta:
        model = Billboard
        fields = [
            'id', 'user', 'name', 'is_active', 'location_type', 'location_type_display',
            'structure_type', 'structure_type_display', 'panel_area',
            'height_from_ground', 'created_at'
        ]


class BillboardCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new billboards with image compression"""
    
    images = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        help_text="List of image objects with compression options"
    )
    
    class Meta:
        model = Billboard
        fields = [
            'name', 'height_from_ground', 'panel_height', 'panel_width',
            'angle', 'radius', 'location_type', 'traffic_direction',
            'facing_info', 'obstruction_info', 'angle_to_road',
            'road_bearing', 'road_width', 'parallel_to_road_elevation',
            'structure_type', 'screen_resolution',
            'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light',
            'opt_hour_info', 'distance_of_closest_neighbor', 'total_neighbors',
            'observation_zone_info', 'visible_zone_info',
            'latitude', 'longitude', 'address',
            'images'
        ]
    
    def validate(self, data):
        """Custom validation for the entire object"""
        # Validate that panel dimensions are reasonable
        if data.get('panel_height', 0) > MAX_PANEL_HEIGHT:
            raise serializers.ValidationError(f"Panel height cannot exceed {MAX_PANEL_HEIGHT} meters.")
        
        if data.get('panel_width', 0) > MAX_PANEL_WIDTH:
            raise serializers.ValidationError(f"Panel width cannot exceed {MAX_PANEL_WIDTH} meters.")
        
        # Validate that height from ground is reasonable
        if data.get('height_from_ground', 0) > MAX_HEIGHT_FROM_GROUND:
            raise serializers.ValidationError(f"Height from ground cannot exceed {MAX_HEIGHT_FROM_GROUND} meters.")
        
        return data
    
    def validate_images(self, value):
        """Validate images data"""
        for image_data in value:
            # Validate required fields
            if 'data' not in image_data:
                raise serializers.ValidationError("Image data is required")
            
            # Validate base64 data
            try:
                data = image_data['data']
                if data.startswith('data:image/'):
                    data = data.split(',')[1]
                base64.b64decode(data)
            except Exception as e:
                raise serializers.ValidationError(f"Invalid base64 image data: {str(e)}")
            
            # Set defaults
            image_data.setdefault('type', 'jpeg')
            image_data.setdefault('caption', '')
            image_data.setdefault('is_primary', False)
            image_data.setdefault('compress', True)
            image_data.setdefault('quality', 85)
        
        return value
    
    def create(self, validated_data):
        """Create billboard with image processing"""
        images_data = validated_data.pop('images', [])
        
        # Create billboard
        billboard = Billboard.objects.create(**validated_data)
        
        # Process images if provided
        if images_data:
            billboard.add_images_during_creation(images_data)
            billboard.save()
        
        return billboard


class BillboardUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating billboards with image compression"""
    
    images = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        help_text="List of image objects with compression options (replaces existing images)"
    )
    
    class Meta:
        model = Billboard
        fields = [
            'name', 'is_active', 'height_from_ground', 'panel_height', 'panel_width',
            'angle', 'radius', 'location_type', 'traffic_direction',
            'facing_info', 'obstruction_info', 'angle_to_road',
            'road_bearing', 'road_width', 'parallel_to_road_elevation',
            'structure_type', 'screen_resolution',
            'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light',
            'opt_hour_info', 'distance_of_closest_neighbor', 'total_neighbors',
            'observation_zone_info', 'visible_zone_info',
            'latitude', 'longitude', 'address',
            'images'
        ]
    
    def validate_name(self, value):
        """Validate billboard name uniqueness (excluding current instance)"""
        instance = self.instance
        if Billboard.objects.filter(name=value).exclude(id=instance.id).exists():
            raise serializers.ValidationError("A billboard with this name already exists.")
        return value
    
    def validate_images(self, value):
        """Validate images data"""
        for image_data in value:
            # Validate required fields
            if 'data' not in image_data:
                raise serializers.ValidationError("Image data is required")
            
            # Validate base64 data
            try:
                data = image_data['data']
                if data.startswith('data:image/'):
                    data = data.split(',')[1]
                base64.b64decode(data)
            except Exception as e:
                raise serializers.ValidationError(f"Invalid base64 image data: {str(e)}")
            
            # Set defaults
            image_data.setdefault('type', 'jpeg')
            image_data.setdefault('caption', '')
            image_data.setdefault('is_primary', False)
            image_data.setdefault('compress', True)
            image_data.setdefault('quality', 85)
        
        return value
    
    def update(self, instance, validated_data):
        """Update billboard with image processing"""
        images_data = validated_data.pop('images', None)
        
        # Update billboard fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Process images if provided (replaces existing images)
        if images_data is not None:
            # Clear existing images and add new ones
            instance.images = []
            instance.add_images_during_creation(images_data)
        
        instance.save()
        return instance


class BillboardPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates with image compression"""
    
    images = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        help_text="List of image objects with compression options"
    )
    
    class Meta:
        model = Billboard
        fields = [
            'name', 'is_active', 'height_from_ground', 'panel_height', 'panel_width',
            'angle', 'radius', 'location_type', 'traffic_direction',
            'facing_info', 'obstruction_info', 'angle_to_road',
            'road_bearing', 'road_width', 'parallel_to_road_elevation',
            'structure_type', 'screen_resolution',
            'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light',
            'opt_hour_info', 'distance_of_closest_neighbor', 'total_neighbors',
            'observation_zone_info', 'visible_zone_info',
            'latitude', 'longitude', 'address',
            'images'
        ]
    
    def validate_images(self, value):
        """Validate images data"""
        for image_data in value:
            # Validate required fields
            if 'data' not in image_data:
                raise serializers.ValidationError("Image data is required")
            
            # Validate base64 data
            try:
                data = image_data['data']
                if data.startswith('data:image/'):
                    data = data.split(',')[1]
                base64.b64decode(data)
            except Exception as e:
                raise serializers.ValidationError(f"Invalid base64 image data: {str(e)}")
            
            # Set defaults
            image_data.setdefault('type', 'jpeg')
            image_data.setdefault('caption', '')
            image_data.setdefault('is_primary', False)
            image_data.setdefault('compress', True)
            image_data.setdefault('quality', 85)
        
        return value
    
    def update(self, instance, validated_data):
        """Update billboard with image processing"""
        images_data = validated_data.pop('images', None)
        
        # Update billboard fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Process images if provided (adds to existing images)
        if images_data is not None:
            # Add new images to existing ones
            for image_data in images_data:
                data = image_data.get('data')
                caption = image_data.get('caption', '')
                is_primary = image_data.get('is_primary', False)
                image_type = image_data.get('type', 'jpeg')
                compress = image_data.get('compress', True)
                quality = image_data.get('quality', 85)
                
                # Use the existing add_image method
                instance.add_image(data, caption, is_primary, image_type, compress, quality)
        
        instance.save()
        return instance


class BillboardAddImageSerializer(serializers.Serializer):
    """Serializer for adding a compressed base64 image to billboard"""
    image_data = serializers.CharField(
        help_text="Base64 encoded image data or data URL"
    )
    caption = serializers.CharField(
        max_length=255, 
        required=False, 
        default="",
        help_text="Image caption/description"
    )
    is_primary = serializers.BooleanField(
        default=False,
        help_text="Whether this should be the primary image"
    )
    image_type = serializers.CharField(
        max_length=20,
        default="jpeg",
        help_text="Image type (jpeg, png, gif, etc.)"
    )
    compress = serializers.BooleanField(
        default=True,
        help_text="Whether to compress the image before storing"
    )
    quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        help_text="JPEG compression quality (1-100, higher = better quality)"
    )
    max_width = serializers.IntegerField(
        min_value=100,
        max_value=4000,
        default=1920,
        help_text="Maximum image width in pixels"
    )
    max_height = serializers.IntegerField(
        min_value=100,
        max_value=4000,
        default=1080,
        help_text="Maximum image height in pixels"
    )
    
    def validate_image_data(self, value):
        """Validate base64 image data"""
        try:
            # Remove data URL prefix if present
            if value.startswith('data:image/'):
                value = value.split(',')[1]
            
            # Validate base64
            base64.b64decode(value)
            return value
        except Exception as e:
            raise serializers.ValidationError(f"Invalid base64 image data: {str(e)}")
    
    def validate_quality(self, value):
        """Validate quality parameter"""
        if value < 1 or value > 100:
            raise serializers.ValidationError("Quality must be between 1 and 100")
        return value


class BillboardRemoveImageSerializer(serializers.Serializer):
    """Serializer for removing an image from billboard"""
    image_index = serializers.IntegerField(
        min_value=0,
        help_text="Index of the image to remove"
    )


class BillboardSetPrimaryImageSerializer(serializers.Serializer):
    """Serializer for setting primary image"""
    image_index = serializers.IntegerField(
        min_value=0,
        help_text="Index of the image to set as primary"
    )


class BillboardFilterSerializer(serializers.Serializer):
    """Serializer for filtering billboards"""
    name = serializers.CharField(required=False)
    location_type = serializers.ChoiceField(choices=LOCATION_TYPE_CHOICES, required=False)
    structure_type = serializers.ChoiceField(choices=STRUCTURE_TYPE_CHOICES, required=False)
    traffic_direction = serializers.ChoiceField(choices=TRAFFIC_DIRECTION_CHOICES, required=False)
    is_active = serializers.BooleanField(required=False)

    has_sound = serializers.BooleanField(required=False)
    has_night_light = serializers.BooleanField(required=False)
    has_spot_light = serializers.BooleanField(required=False)
    has_back_light = serializers.BooleanField(required=False)
    created_after = serializers.DateTimeField(required=False)
    created_before = serializers.DateTimeField(required=False)


 