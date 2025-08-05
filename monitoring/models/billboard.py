from django.db import models
from django.utils import timezone
from shared.constants import (
    LOCATION_TYPE_CHOICES, TRAFFIC_DIRECTION_CHOICES, STRUCTURE_TYPE_CHOICES,
    DEFAULT_LOCATION_TYPE, DEFAULT_TRAFFIC_DIRECTION, DEFAULT_STRUCTURE_TYPE,
    DEFAULT_TOTAL_NEIGHBORS, CONDITION_CHOICES,DEFAULT_BILLBOARD_TYPE,FACING_INFO_CHOICES,DEFAULT_FACING_INFO
)
from authentication.models import CustomUser
import base64
import json
import io
from PIL import Image
import gzip

from shared.constants.billboard import BILLBOARD_TYPE

class Billboard(models.Model):
    """
    Billboard model for monitoring and analytics
    """
    
    # User ownership
    user = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='monitoring_billboards'  # Unique related_name
    )
    
    # Basic Information
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    # Status and Condition - Multiple comma-separated values
    condition = models.TextField(
        default='good',
        help_text="Current conditions of the billboard (comma-separated: good,maintenance,damaged)"
    )
    
    # Physical Dimensions
    height_from_ground = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        help_text="Height from ground in meters"
    )
    panel_height = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        help_text="Panel height in meters"
    )
    panel_width = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        help_text="Panel width in meters"
    )
    
    # Location and Positioning
    angle = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        help_text="Angle in degrees"
    )
    radius = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        help_text="Radius in meters"
    )
    
    # Location Types
    location_type = models.CharField(
        max_length=20, 
        choices=LOCATION_TYPE_CHOICES,
        default=DEFAULT_LOCATION_TYPE
    )
    
    # Traffic Information
    traffic_direction = models.CharField(
        max_length=15, 
        choices=TRAFFIC_DIRECTION_CHOICES,
        default=DEFAULT_TRAFFIC_DIRECTION
    )
    
    # Facing and Visibility
    facing_info = models.TextField(
        blank=True, 
        help_text="Detailed facing information"
    )
    obstruction_info = models.TextField(
        blank=True, 
        help_text="Information about obstructions"
    )
    angle_to_road = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        help_text="Angle to road in degrees"
    )
    
    # Road Information
    road_bearing = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        help_text="Road bearing in degrees"
    )
    road_width = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        help_text="Road width in meters"
    )
    parallel_to_road_elevation = models.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        help_text="Parallel to road elevation in meters"
    )
    
    # Structure Information
    structure_type = models.CharField(
        max_length=20, 
        choices=STRUCTURE_TYPE_CHOICES,
        default=DEFAULT_STRUCTURE_TYPE
    )
    type=models.CharField(
        max_length=20,
        choices=BILLBOARD_TYPE,
        default=DEFAULT_BILLBOARD_TYPE
    )   
    # Display Technology
    screen_resolution = models.CharField(
        max_length=50, 
        blank=True,
        help_text="Screen resolution (e.g., 1920x1080)"
    )
    
    # Lighting Features
    has_sound = models.BooleanField(default=False)
    has_night_light = models.BooleanField(default=False)
    has_spot_light = models.BooleanField(default=False)
    has_back_light = models.BooleanField(default=False)
    
    # Operating Information
    opt_hour_info = models.TextField(
        blank=True, 
        help_text="Operating hours information"
    )
    
    # Neighbor Information
    distance_of_closest_neighbor = models.DecimalField(
        max_digits=8, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Distance to closest neighbor billboard in meters"
    )
    total_neighbors = models.PositiveIntegerField(
        default=DEFAULT_TOTAL_NEIGHBORS,
        help_text="Total number of neighboring billboards"
    )
    
    # Zone Information
    observation_zone_info = models.TextField(
        blank=True, 
        help_text="Observation zone details"
    )
    visible_zone_info = models.TextField(
        blank=True, 
        help_text="Visible zone details"
    )
    face = models.IntegerField(
        choices=FACING_INFO_CHOICES,
        default=DEFAULT_FACING_INFO
    )
    # Geographic Information
    latitude = models.DecimalField(
        max_digits=10, 
        decimal_places=8, 
        null=True, 
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=11, 
        decimal_places=8, 
        null=True, 
        blank=True
    )
    address = models.TextField(blank=True)
    
    # Images field to store compressed base64 encoded images as JSON
    images = models.JSONField(
        default=list,
        blank=True,
        help_text="List of compressed base64 encoded image objects with data, caption, is_primary fields"
    )
    
    # Metadata
    created_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='monitoring_created_billboards'  # Unique related_name
    )
    last_updated_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='monitoring_updated_billboards'  # Unique related_name
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Monitoring Billboard"
        verbose_name_plural = "Monitoring Billboards"
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['location_type']),
            models.Index(fields=['structure_type']),
            models.Index(fields=['is_active']),
            models.Index(fields=['condition']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.location_type} ({self.condition})"
    
    @staticmethod
    def compress_image_base64(image_data, quality=85, max_size=(1920, 1080)):
        """
        Compress image and return compressed base64 string
        
        Args:
            image_data: Base64 encoded image data
            quality: JPEG quality (1-100)
            max_size: Maximum dimensions (width, height)
        
        Returns:
            Compressed base64 string
        """
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image/'):
                image_data = image_data.split(',')[1]
            
            # Decode base64 to bytes
            image_bytes = base64.b64decode(image_data)
            
            # Open image with PIL
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary (for JPEG compression)
            if image.mode in ('RGBA', 'LA', 'P'):
                # Create white background
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = background
            
            # Resize if larger than max_size
            if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
                image.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Compress and convert to base64
            output_buffer = io.BytesIO()
            image.save(output_buffer, format='JPEG', quality=quality, optimize=True)
            compressed_bytes = output_buffer.getvalue()
            
            # Encode to base64
            compressed_base64 = base64.b64encode(compressed_bytes).decode('utf-8')
            
            return compressed_base64
            
        except Exception as e:
            raise ValueError(f"Error compressing image: {str(e)}")
    
    @staticmethod
    def decompress_image_base64(compressed_base64):
        """
        Decompress base64 image data (for API responses)
        
        Args:
            compressed_base64: Compressed base64 string
        
        Returns:
            Decompressed base64 string
        """
        try:
            # Decode base64
            compressed_bytes = base64.b64decode(compressed_base64)
            
            # Decompress with gzip
            decompressed_bytes = gzip.decompress(compressed_bytes)
            
            # Re-encode to base64
            decompressed_base64 = base64.b64encode(decompressed_bytes).decode('utf-8')
            
            return decompressed_base64
            
        except Exception as e:
            # If decompression fails, return original (might not be compressed)
            return compressed_base64
    
    @property
    def panel_area(self):
        """Calculate panel area in square meters"""
        return float(self.panel_height * self.panel_width)
    
    @property
    def visibility_zone_area(self):
        """Calculate visibility zone area (approximate)"""
        if self.radius:
            import math
            return math.pi * float(self.radius) ** 2
        return 0
    
    @property
    def conditions_list(self):
        """Get conditions as a list"""
        if not self.condition:
            return []
        return [cond.strip() for cond in self.condition.split(',') if cond.strip()]
    
    @property
    def primary_condition(self):
        """Get the primary (first) condition"""
        conditions = self.conditions_list
        return conditions[0] if conditions else 'good'
    
    @property
    def has_condition(self, condition_name):
        """Check if billboard has a specific condition"""
        return condition_name in self.conditions_list
    
    @property
    def status_summary(self):
        """Get a summary of the billboard status"""
        if not self.is_active:
            return "Inactive"
        
        conditions = self.conditions_list
        if not conditions and 'good' in conditions:
            return "Active"
        
        # Check for critical conditions first
        if 'good' not in conditions:
            return ','.join(conditions)
        else:
            return "Unknown"
    
    def add_condition(self, condition_name):
        """Add a condition to the billboard"""
        conditions = self.conditions_list
        if condition_name not in conditions:
            conditions.append(condition_name)
            self.condition = ','.join(conditions)
            self.save()
        return self.condition
    
    def remove_condition(self, condition_name):
        """Remove a condition from the billboard"""
        conditions = self.conditions_list
        if condition_name in conditions:
            conditions.remove(condition_name)
            self.condition = ','.join(conditions) if conditions else 'good'
            self.save()
        return self.condition
    
    def set_conditions(self, conditions_list):
        """Set multiple conditions at once"""
        if isinstance(conditions_list, str):
            conditions_list = [cond.strip() for cond in conditions_list.split(',') if cond.strip()]
        self.condition = ','.join(conditions_list) if conditions_list else 'good'
        self.save()
        return self.condition
    
    def clear_conditions(self):
        """Clear all conditions and set to default"""
        self.condition = 'good'
        self.save()
        return self.condition
    
    @property
    def primary_image(self):
        """Get the primary image for this billboard"""
        if self.images:
            for image in self.images:
                if image.get('is_primary', False):
                    return image
        return None
    
    @property
    def all_images(self):
        """Get all images for this billboard"""
        return self.images or []
    
    @property
    def image_count(self):
        """Get the number of images for this billboard"""
        return len(self.images) if self.images else 0
    
    def add_image(self, image_data, caption="", is_primary=False, image_type="jpeg", compress=True, quality=85):
        """Add a compressed base64 encoded image to the billboard"""
        if not self.images:
            self.images = []
        
        # Validate base64 data
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image/'):
                image_data = image_data.split(',')[1]
            
            # Validate base64
            base64.b64decode(image_data)
        except Exception as e:
            raise ValueError(f"Invalid base64 image data: {str(e)}")
        
        # Compress image if requested
        if compress:
            try:
                compressed_data = self.compress_image_base64(image_data, quality=quality)
                original_size = len(image_data)
                compressed_size = len(compressed_data)
                compression_ratio = (1 - compressed_size / original_size) * 100
                print(f"Image compressed: {original_size} -> {compressed_size} bytes ({compression_ratio:.1f}% reduction)")
                image_data = compressed_data
            except Exception as e:
                print(f"Compression failed, using original: {str(e)}")
        
        # If this is primary, unset other primary images
        if is_primary:
            for image in self.images:
                image['is_primary'] = False
        
        # Add new image
        new_image = {
            'data': image_data,
            'type': image_type,
            'caption': caption,
            'is_primary': is_primary,
            'created_at': timezone.now().isoformat(),
            'compressed': compress
        }
        
        self.images.append(new_image)
        self.save()
        return new_image
    
    def add_image_from_file(self, file_path, caption="", is_primary=False, compress=True, quality=85):
        """Add an image from file path (converts to base64 and compresses)"""
        try:
            with open(file_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
                return self.add_image(image_data, caption, is_primary, compress=compress, quality=quality)
        except Exception as e:
            raise ValueError(f"Error reading image file: {str(e)}")
    
    def remove_image(self, image_index):
        """Remove an image by index"""
        if self.images and 0 <= image_index < len(self.images):
            removed_image = self.images.pop(image_index)
            self.save()
            return removed_image
        return None
    
    def set_primary_image(self, image_index):
        """Set an image as primary by index"""
        if self.images and 0 <= image_index < len(self.images):
            # Unset all primary images
            for image in self.images:
                image['is_primary'] = False
            
            # Set the specified image as primary
            self.images[image_index]['is_primary'] = True
            self.save()
            return True
        return False
    
    def get_image_data_url(self, image_index=None, decompress=True):
        """Get image as data URL for display"""
        if image_index is not None:
            if 0 <= image_index < len(self.images):
                image = self.images[image_index]
                image_data = image['data']
                
                # Decompress if needed
                if decompress and image.get('compressed', False):
                    try:
                        image_data = self.decompress_image_base64(image_data)
                    except Exception as e:
                        print(f"Decompression failed: {str(e)}")
                
                return f"data:image/{image.get('type', 'jpeg')};base64,{image_data}"
        elif self.primary_image:
            image_data = self.primary_image['data']
            
            # Decompress if needed
            if decompress and self.primary_image.get('compressed', False):
                try:
                    image_data = self.decompress_image_base64(image_data)
                except Exception as e:
                    print(f"Decompression failed: {str(e)}")
            
            return f"data:image/{self.primary_image.get('type', 'jpeg')};base64,{image_data}"
        return None
    
    def get_image_size(self, image_index=0):
        """Get image size in bytes"""
        if 0 <= image_index < len(self.images):
            image_data = self.images[image_index]['data']
            return len(base64.b64decode(image_data))
        return 0 

    def save(self, *args, **kwargs):
        """Override save to handle image compression during creation"""
        # Process images if they exist and need compression
        if hasattr(self, '_images_to_process') and self._images_to_process:
            if not self.images:
                self.images = []
            
            for image_data in self._images_to_process:
                # Extract image info
                data = image_data.get('data')
                caption = image_data.get('caption', '')
                is_primary = image_data.get('is_primary', False)
                image_type = image_data.get('type', 'jpeg')
                compress = image_data.get('compress', True)
                quality = image_data.get('quality', 85)
                
                # Compress if requested
                if compress and data:
                    try:
                        compressed_data = self.compress_image_base64(data, quality=quality)
                        original_size = len(data)
                        compressed_size = len(compressed_data)
                        compression_ratio = (1 - compressed_size / original_size) * 100
                        print(f"Image compressed during creation: {original_size} -> {compressed_size} bytes ({compression_ratio:.1f}% reduction)")
                        data = compressed_data
                    except Exception as e:
                        print(f"Compression failed during creation: {str(e)}")
                
                # If this is primary, unset other primary images
                if is_primary:
                    for image in self.images:
                        image['is_primary'] = False
                
                # Add processed image
                new_image = {
                    'data': data,
                    'type': image_type,
                    'caption': caption,
                    'is_primary': is_primary,
                    'created_at': timezone.now().isoformat(),
                    'compressed': compress
                }
                
                self.images.append(new_image)
            
            # Clear the processing list
            self._images_to_process = []
        
        super().save(*args, **kwargs)
    
    def add_images_during_creation(self, images_data):
        """Add images to be processed during billboard creation"""
        self._images_to_process = images_data
        return self 