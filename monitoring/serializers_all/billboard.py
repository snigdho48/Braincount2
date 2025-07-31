from rest_framework import serializers
from monitoring.models import Billboard
import base64


class BillboardSerializer(serializers.ModelSerializer):
    """Serializer for Billboard model"""
    
    conditions_list = serializers.ReadOnlyField()
    primary_condition = serializers.ReadOnlyField()
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class BillboardListSerializer(serializers.ModelSerializer):
    """Serializer for listing Billboard with basic info"""
    
    conditions_list = serializers.ReadOnlyField()
    primary_condition = serializers.ReadOnlyField()
    
    class Meta:
        model = Billboard
        fields = (
            'id', 'name', 'is_active', 'condition', 'conditions_list', 'primary_condition',
            'location_type', 'structure_type', 'latitude', 'longitude', 'address', 
            'created_at', 'updated_at'
        )


class BillboardDetailSerializer(serializers.ModelSerializer):
    """Serializer for detailed Billboard view"""
    
    panel_area = serializers.ReadOnlyField()
    visibility_zone_area = serializers.ReadOnlyField()
    status_summary = serializers.ReadOnlyField()
    primary_image = serializers.ReadOnlyField()
    image_count = serializers.ReadOnlyField()
    conditions_list = serializers.ReadOnlyField()
    primary_condition = serializers.ReadOnlyField()
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


class BillboardStatusSerializer(serializers.ModelSerializer):
    """Serializer for updating billboard status"""
    
    class Meta:
        model = Billboard
        fields = ('is_active', 'condition')


class BillboardConditionSerializer(serializers.ModelSerializer):
    """Serializer for updating billboard condition"""
    
    class Meta:
        model = Billboard
        fields = ('condition',)


class BillboardActiveSerializer(serializers.ModelSerializer):
    """Serializer for updating billboard active status"""
    
    class Meta:
        model = Billboard
        fields = ('is_active',)


class BillboardAddConditionSerializer(serializers.Serializer):
    """Serializer for adding a condition to billboard"""
    condition = serializers.CharField(max_length=50, help_text="Condition to add")


class BillboardRemoveConditionSerializer(serializers.Serializer):
    """Serializer for removing a condition from billboard"""
    condition = serializers.CharField(max_length=50, help_text="Condition to remove")


class BillboardSetConditionsSerializer(serializers.Serializer):
    """Serializer for setting multiple conditions"""
    conditions = serializers.CharField(
        max_length=500, 
        help_text="Comma-separated conditions (e.g., good,maintenance,damaged)"
    )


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


class BillboardImageSerializer(serializers.Serializer):
    """Serializer for individual image data"""
    data = serializers.CharField(help_text="Base64 encoded image data")
    type = serializers.CharField(help_text="Image type (jpeg, png, etc.)")
    caption = serializers.CharField(help_text="Image caption")
    is_primary = serializers.BooleanField(help_text="Whether this is the primary image")
    created_at = serializers.CharField(help_text="Creation timestamp")
    compressed = serializers.BooleanField(help_text="Whether the image is compressed")
    data_url = serializers.CharField(help_text="Complete data URL for display")


# Filter Serializers
class BillboardFilterSerializer(serializers.Serializer):
    """Filter serializer for Billboard"""
    name = serializers.CharField(required=False)
    is_active = serializers.BooleanField(required=False)
    condition = serializers.CharField(required=False)
    location_type = serializers.CharField(required=False)
    structure_type = serializers.CharField(required=False)
    user = serializers.IntegerField(required=False)
    created_by = serializers.IntegerField(required=False)


class BillboardSearchSerializer(serializers.Serializer):
    """Search serializer for Billboard"""
    search = serializers.CharField(required=False)
    condition_in = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    location_type_in = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    structure_type_in = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )


class BillboardCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating billboards with optional image compression"""
    
    images = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        help_text="List of image objects with compression options"
    )
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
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
    """Serializer for updating billboards with optional image compression"""
    
    images = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        help_text="List of image objects with compression options (replaces existing images)"
    )
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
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
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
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


 