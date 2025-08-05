from rest_framework import serializers
from monitoring.models import Billboard
import base64


class MonitoringBillboardSerializer(serializers.ModelSerializer):
    """Main Billboard serializer for all operations"""
    
    conditions_list = serializers.ReadOnlyField()
    primary_condition = serializers.ReadOnlyField()
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'conditions_list', 'primary_condition')


class MonitoringBillboardListSerializer(serializers.ModelSerializer):
    """Serializer for listing Billboard with basic info"""
    
    conditions_list = serializers.ReadOnlyField()
    primary_condition = serializers.ReadOnlyField()
    size = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = Billboard
        fields = (
            'id', 'name', 'is_active', 'condition', 'conditions_list', 'primary_condition',
            'location_type', 'structure_type', 'latitude', 'longitude', 'address', 'latitude','longitude','size','type',
            'created_at', 'updated_at','address','face'
        )
    def get_size(self, obj):
        return f"{obj.panel_width} x {obj.panel_height}"

class MonitoringBillboardDetailSerializer(serializers.ModelSerializer):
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
        read_only_fields = ('created_at', 'updated_at', 'panel_area', 'visibility_zone_area', 'status_summary', 'primary_image', 'image_count', 'conditions_list', 'primary_condition')


class BillboardImageInputSerializer(serializers.Serializer):
    """Serializer for input image data when creating/updating billboards"""
    data = serializers.CharField(
        help_text="Base64 encoded image data or data URL (e.g., data:image/jpeg;base64,/9j/4AAQ...)"
    )
    type = serializers.CharField(
        default="jpeg",
        help_text="Image type (jpeg, png, gif, etc.)"
    )
    caption = serializers.CharField(
        default="",
        help_text="Image caption/description"
    )
    is_primary = serializers.BooleanField(
        default=False,
        help_text="Whether this should be the primary image"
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


class MonitoringBillboardCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating billboards with optional image compression"""
    
    images = serializers.ListField(
        child=BillboardImageInputSerializer(),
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


class MonitoringBillboardUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating billboards with optional image compression"""
    
    images = serializers.ListField(
        child=BillboardImageInputSerializer(),
        required=False,
        help_text="List of image objects with compression options (replaces existing images)"
    )
    
    class Meta:
        model = Billboard
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate_images(self, value):
        print(len(value))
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


class MonitoringBillboardPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates with image compression"""
    
    images = serializers.ListField(
        child=BillboardImageInputSerializer(),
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
            instance.images= []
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