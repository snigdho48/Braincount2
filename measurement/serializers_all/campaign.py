from rest_framework import serializers
from measurement.models import Campaign, Billboard
from measurement.serializers_all.billboard import BillboardListSerializer, MeasurementUserSerializer
from django.utils import timezone
from django.db import transaction
from shared.constants import CAMPAIGN_STATUS_CHOICES


class CampaignSerializer(serializers.ModelSerializer):
    """Main Campaign serializer"""
    user = MeasurementUserSerializer(read_only=True)
    created_by = MeasurementUserSerializer(read_only=True)
    last_updated_by = MeasurementUserSerializer(read_only=True)
    billboards = BillboardListSerializer(many=True, read_only=True)
    billboard_count = serializers.ReadOnlyField()
    active_billboard_count = serializers.ReadOnlyField()
    total_billboard_count = serializers.ReadOnlyField()
    is_running = serializers.ReadOnlyField()
    is_upcoming = serializers.ReadOnlyField()
    is_completed = serializers.ReadOnlyField()
    duration_days = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'name', 'description', 'start_date', 'end_date',
            'xlsx_data', 'billboards', 'billboard_count', 'active_billboard_count',
            'total_billboard_count', 'is_active', 'status', 'created_at', 'updated_at',
            'created_by', 'last_updated_by',
            'is_running', 'is_upcoming', 'is_completed', 'duration_days'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by', 'last_updated_by']
    
    def validate_name(self, value):
        """Validate campaign name uniqueness"""
        if Campaign.objects.filter(name=value).exists():
            raise serializers.ValidationError("A campaign with this name already exists.")
        return value
    
    def validate(self, data):
        """Validate campaign dates"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date:
            if start_date >= end_date:
                raise serializers.ValidationError("End date must be after start date.")
            
            if start_date < timezone.now():
                raise serializers.ValidationError("Start date cannot be in the past.")
        
        return data
    
    def create(self, validated_data):
        """Create a new campaign with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
            validated_data['last_updated_by'] = request.user
            validated_data['user'] = request.user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Update campaign with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        return super().update(instance, validated_data)


class CampaignListSerializer(serializers.ModelSerializer):
    """Simplified serializer for campaign lists"""
    user = MeasurementUserSerializer(read_only=True)
    billboard_count = serializers.ReadOnlyField()
    active_billboard_count = serializers.ReadOnlyField()
    total_billboard_count = serializers.ReadOnlyField()
    is_running = serializers.ReadOnlyField()
    is_upcoming = serializers.ReadOnlyField()
    is_completed = serializers.ReadOnlyField()
    duration_days = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'name', 'description', 'start_date', 'end_date',
            'xlsx_data', 'billboard_count', 'active_billboard_count', 'total_billboard_count',
            'is_active', 'status', 'is_running', 'is_upcoming', 'is_completed', 'duration_days',
            'created_at'
        ]


class CampaignCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new campaigns"""
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True,
        help_text="List of billboard IDs to associate with this campaign"
    )
    user_id = serializers.IntegerField(
        required=False,
        write_only=True,
        help_text="User ID to assign to the campaign (if current user is not a client)"
    )
    
    # XLSX upload fields
    xlsx_base64_data = serializers.CharField(
        required=False,
        write_only=True,
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    xlsx_compress = serializers.BooleanField(
        default=True,
        required=False,
        write_only=True,
        help_text="Whether to compress the XLSX data"
    )
    xlsx_quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        required=False,
        write_only=True,
        help_text="Compression quality for XLSX data (1-100)"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'billboard_ids',
            'xlsx_base64_data', 'xlsx_compress', 'xlsx_quality', 'user_id'
        ]
    
    def validate_billboard_ids(self, value):
        """Validate billboard IDs"""
        if value:
            # Check if all billboards exist and belong to the appropriate user
            request = self.context.get('request')
            if request and hasattr(request, 'user'):
                current_user = request.user
                
                # Get the target user for billboard validation
                target_user = current_user
                
                # If current user is admin/staff and user_id is provided in data, use that user for validation
                if (current_user.is_superuser or current_user.is_staff or current_user.groups.filter(name='admin').exists()) and 'user_id' in self.initial_data:
                    try:
                        from authentication.models import CustomUser
                        target_user = CustomUser.objects.get(id=self.initial_data['user_id'])
                    except CustomUser.DoesNotExist:
                        # If user_id is invalid, we'll handle this in create method
                        pass
                
                if current_user.is_superuser or current_user.is_staff or current_user.groups.filter(name='admin').exists():
                    # Admin can use any billboards, but if user_id is provided, 
                    # billboards should belong to that user
                    if target_user != current_user:
                        # Check if billboards belong to the target user
                        existing_billboards = Billboard.objects.filter(id__in=value, user=target_user)
                    else:
                        # Admin can use any billboards
                        existing_billboards = Billboard.objects.filter(id__in=value)
                else:
                    # Regular users can only use their own billboards
                    existing_billboards = Billboard.objects.filter(id__in=value, user=target_user)
                
                existing_ids = set(existing_billboards.values_list('id', flat=True))
                invalid_ids = set(value) - existing_ids
                
                if invalid_ids:
                    raise serializers.ValidationError(f"Invalid billboard IDs: {invalid_ids}")
        
        return value
    
    def validate_xlsx_base64_data(self, value):
        """Validate XLSX base64 data"""
        if not value:
            return value
        
        import base64
        import json
        import io
        import pandas as pd
        
        try:
            # Handle different data URL formats
            if value.startswith('data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,'):
                value = value.split(',')[1]
            elif value.startswith('data:application/json;base64,'):
                value = value.split(',')[1]
            
            # Validate base64 format
            try:
                decoded_bytes = base64.b64decode(value)
            except Exception as e:
                raise serializers.ValidationError(f"Invalid base64 format: {str(e)}")
            
            # Check if decoded data is empty
            if not decoded_bytes:
                raise serializers.ValidationError("Decoded base64 data is empty")
            
            # Try to read as XLSX file first
            try:
                xlsx_file = io.BytesIO(decoded_bytes)
                df = pd.read_excel(xlsx_file, engine='openpyxl')
                
                # Basic validation - check if we can read the file
                if df.empty:
                    raise serializers.ValidationError("XLSX file appears to be empty")
                
                return value
                
            except Exception as xlsx_error:
                # If XLSX reading fails, try to decode as JSON
                try:
                    # Try different encodings
                    encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                    json_string = None
                    used_encoding = None
                    
                    for encoding in encodings_to_try:
                        try:
                            json_string = decoded_bytes.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            continue
                    
                    if json_string is None:
                        # If all encodings fail, try to decode with error handling
                        try:
                            json_string = decoded_bytes.decode('utf-8', errors='replace')
                            used_encoding = 'utf-8 (with error replacement)'
                        except Exception as e:
                            raise serializers.ValidationError(f"Unable to decode base64 data with any supported encoding. Error: {str(e)}")
                    
                    # Validate JSON format
                    try:
                        json.loads(json_string)
                    except json.JSONDecodeError as e:
                        raise serializers.ValidationError(f"Invalid JSON format: {str(e)}. Used encoding: {used_encoding}")
                    
                    return value
                    
                except Exception as json_error:
                    raise serializers.ValidationError(f"Failed to process data as XLSX file: {str(xlsx_error)}. Also failed to process as JSON: {str(json_error)}")
            
        except serializers.ValidationError:
            raise
        except Exception as e:
            raise serializers.ValidationError(f"Invalid XLSX base64 data: {str(e)}")
    
    @transaction.atomic
    def create(self, validated_data):
        """Create campaign and associate billboards"""
        billboard_ids = validated_data.pop('billboard_ids', [])
        user_id = validated_data.pop('user_id', None)
        
        # Extract XLSX data
        xlsx_base64_data = validated_data.pop('xlsx_base64_data', None)
        xlsx_compress = validated_data.pop('xlsx_compress', True)
        xlsx_quality = validated_data.pop('xlsx_quality', 85)
        
        # Determine the user for the campaign
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            current_user = request.user
            
            # Check if current user is a client
            is_client = current_user.groups.filter(name='client').exists()
            
            if is_client:
                # If current user is a client, assign them to the campaign
                campaign_user = current_user
            elif user_id:
                # If current user is not a client and user_id is provided, search for that user
                try:
                    from authentication.models import CustomUser
                    campaign_user = CustomUser.objects.get(id=user_id)
                except CustomUser.DoesNotExist:
                    raise serializers.ValidationError(f"User with ID {user_id} not found")
            else:
                # Default to current user if no user_id provided
                campaign_user = current_user
            
            # Set the user for the campaign
            validated_data['user'] = campaign_user
        
        # Create the campaign
        campaign = super().create(validated_data)
        
        # Process XLSX data if provided
        if xlsx_base64_data:
            try:
                campaign.upload_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
            except Exception as e:
                # If XLSX processing fails, the transaction will be rolled back
                # due to the @transaction.atomic decorator
                raise serializers.ValidationError(f"Failed to process XLSX data: {str(e)}")
        
        # Associate billboards
        if billboard_ids:
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            campaign.billboards.set(billboards)
        
        return campaign


class CampaignUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating campaigns"""
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True,
        help_text="List of billboard IDs to associate with this campaign"
    )
    
    # XLSX upload fields
    xlsx_base64_data = serializers.CharField(
        required=False,
        write_only=True,
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    xlsx_compress = serializers.BooleanField(
        default=True,
        required=False,
        write_only=True,
        help_text="Whether to compress the XLSX data"
    )
    xlsx_quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        required=False,
        write_only=True,
        help_text="Compression quality for XLSX data (1-100)"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'billboard_ids',
            'xlsx_base64_data', 'xlsx_compress', 'xlsx_quality'
        ]
    
    def validate_name(self, value):
        """Validate campaign name uniqueness (excluding current instance)"""
        instance = self.instance
        if Campaign.objects.filter(name=value).exclude(id=instance.id).exists():
            raise serializers.ValidationError("A campaign with this name already exists.")
        return value
    
    def validate_billboard_ids(self, value):
        """Validate billboard IDs"""
        if value:
            # Check if all billboards exist and belong to the appropriate user
            request = self.context.get('request')
            if request and hasattr(request, 'user'):
                current_user = request.user
                
                # For updates, we need to check if the campaign belongs to the user
                # or if the user is admin/staff
                if current_user.is_superuser or current_user.is_staff:
                    # Admin can use any billboards
                    existing_billboards = Billboard.objects.filter(id__in=value)
                else:
                    # Regular users can only use their own billboards
                    existing_billboards = Billboard.objects.filter(id__in=value, user=current_user)
                
                existing_ids = set(existing_billboards.values_list('id', flat=True))
                invalid_ids = set(value) - existing_ids
                
                if invalid_ids:
                    raise serializers.ValidationError(f"Invalid billboard IDs: {invalid_ids}")
        
        return value
    
    def update(self, instance, validated_data):
        """Update campaign and billboard associations"""
        billboard_ids = validated_data.pop('billboard_ids', None)
        
        # Extract XLSX data
        xlsx_base64_data = validated_data.pop('xlsx_base64_data', None)
        xlsx_compress = validated_data.pop('xlsx_compress', True)
        xlsx_quality = validated_data.pop('xlsx_quality', 85)
        
        # Update the campaign
        campaign = super().update(instance, validated_data)
        
        # Process XLSX data if provided
        if xlsx_base64_data:
            try:
                if campaign.xlsx_data:
                    # Update existing XLSX data
                    campaign.update_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
                else:
                    # Upload new XLSX data
                    campaign.upload_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
            except Exception as e:
                # If XLSX processing fails, still update the campaign but log the error
                pass
        
        # Update billboard associations if provided
        if billboard_ids is not None:
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            campaign.billboards.set(billboards)
        
        return campaign


class CampaignFilterSerializer(serializers.Serializer):
    """Serializer for filtering campaigns"""
    id = serializers.IntegerField(required=False)
    start_date = serializers.DateTimeField(required=False)
    end_date = serializers.DateTimeField(required=False)
    start_time = serializers.TimeField(
        required=False, 
        input_formats=['%H:%M', '%H:%M:%S'],
        help_text="Filter campaigns by start time (HH:MM or HH:MM:SS)"
    )
    end_time = serializers.TimeField(
        required=False, 
        input_formats=['%H:%M', '%H:%M:%S'],
        help_text="Filter campaigns by end time (HH:MM or HH:MM:SS)"
    )
    name = serializers.CharField(required=False)
    status = serializers.ChoiceField(
        choices=CAMPAIGN_STATUS_CHOICES,
        required=False,
        help_text="Filter campaigns by status"
    )
    billboard_location_types = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="Filter campaigns by billboard location types (highway, urban, suburban, etc.)"
    )
    billboard_structure_types = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="Filter campaigns by billboard structure types (freestanding, building_mounted, etc.)"
    )
    is_active = serializers.BooleanField(required=False,default=True)


class CampaignPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates of campaigns"""
    
    # XLSX upload fields
    xlsx_base64_data = serializers.CharField(
        required=False,
        write_only=True,
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    xlsx_compress = serializers.BooleanField(
        default=True,
        required=False,
        write_only=True,
        help_text="Whether to compress the XLSX data"
    )
    xlsx_quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        required=False,
        write_only=True,
        help_text="Compression quality for XLSX data (1-100)"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'xlsx_data', 'xlsx_base64_data', 
            'xlsx_compress', 'xlsx_quality'
        ]
    
    def validate_name(self, value):
        """Validate campaign name uniqueness (excluding current instance)"""
        instance = self.instance
        if Campaign.objects.filter(name=value).exclude(id=instance.id).exists():
            raise serializers.ValidationError("A campaign with this name already exists.")
        return value
    
    def validate(self, data):
        """Validate campaign dates"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date:
            if start_date >= end_date:
                raise serializers.ValidationError("End date must be after start date.")
        
        return data
    
    def update(self, instance, validated_data):
        """Update campaign with user tracking and XLSX data"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        
        # Extract XLSX data
        xlsx_base64_data = validated_data.pop('xlsx_base64_data', None)
        xlsx_compress = validated_data.pop('xlsx_compress', True)
        xlsx_quality = validated_data.pop('xlsx_quality', 85)
        
        # Update the campaign
        campaign = super().update(instance, validated_data)
        
        # Process XLSX data if provided
        if xlsx_base64_data:
            try:
                if campaign.xlsx_data:
                    # Update existing XLSX data
                    campaign.update_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
                else:
                    # Upload new XLSX data
                    campaign.upload_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
            except Exception as e:
                # If XLSX processing fails, still update the campaign but log the error
                pass
        
        return campaign


class CampaignXlsxUploadSerializer(serializers.Serializer):
    """Serializer for uploading XLSX data as base64 with compression"""
    
    base64_data = serializers.CharField(
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    compress = serializers.BooleanField(
        default=True,
        help_text="Whether to compress the data before storing"
    )
    quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        help_text="Compression quality (1-100, higher = better compression)"
    )
    
    def validate_base64_data(self, value):
        """Validate base64 data"""
        import base64
        import json
        
        try:
            # Handle data URL format
            if value.startswith('data:application/json;base64,'):
                value = value.split(',')[1]
            
            # Decode base64 with better encoding handling
            decoded_bytes = base64.b64decode(value)
            
            # Try different encodings
            encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            json_string = None
            
            for encoding in encodings_to_try:
                try:
                    json_string = decoded_bytes.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if json_string is None:
                # If all encodings fail, try to decode with error handling
                try:
                    json_string = decoded_bytes.decode('utf-8', errors='replace')
                except Exception:
                    raise serializers.ValidationError("Unable to decode base64 data with any supported encoding")
            
            # Validate JSON
            json.loads(json_string)
            
            return value
            
        except Exception as e:
            raise serializers.ValidationError(f"Invalid base64 JSON data: {str(e)}")
    
    def validate_quality(self, value):
        """Validate compression quality"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Quality must be between 1 and 100")
        return value


class CampaignXlsxResponseSerializer(serializers.Serializer):
    """Serializer for XLSX upload response"""
    
    success = serializers.BooleanField(help_text="Whether the upload was successful")
    message = serializers.CharField(help_text="Upload result message")
    compression_info = serializers.DictField(
        required=False,
        help_text="Compression information if data was compressed"
    )
    data_size = serializers.DictField(
        required=False,
        help_text="Data size information"
    )
    upload_info = serializers.DictField(
        required=False,
        help_text="Upload metadata"
    )


class CampaignXlsxUpdateSerializer(serializers.Serializer):
    """Serializer for updating XLSX data as base64 with compression"""
    
    base64_data = serializers.CharField(
        help_text="New base64 encoded XLSX file data or JSON data to replace existing data"
    )
    compress = serializers.BooleanField(
        default=True,
        help_text="Whether to compress the updated data"
    )
    quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        help_text="Compression quality for updated data (1-100, higher = better compression)"
    )
    
    def validate_base64_data(self, value):
        """Validate base64 data"""
        import base64
        import json
        
        try:
            # Handle data URL format
            if value.startswith('data:application/json;base64,'):
                value = value.split(',')[1]
            
            # Decode base64 with better encoding handling
            decoded_bytes = base64.b64decode(value)
            
            # Try different encodings
            encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            json_string = None
            
            for encoding in encodings_to_try:
                try:
                    json_string = decoded_bytes.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if json_string is None:
                # If all encodings fail, try to decode with error handling
                try:
                    json_string = decoded_bytes.decode('utf-8', errors='replace')
                except Exception:
                    raise serializers.ValidationError("Unable to decode base64 data with any supported encoding")
            
            # Validate JSON
            json.loads(json_string)
            
            return value
            
        except Exception as e:
            raise serializers.ValidationError(f"Invalid base64 JSON data: {str(e)}")
    
    def validate_quality(self, value):
        """Validate compression quality"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Quality must be between 1 and 100")
        return value


 