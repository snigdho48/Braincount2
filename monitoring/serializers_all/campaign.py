from rest_framework import serializers
from django.db import transaction
from django.utils.dateparse import parse_date, parse_datetime
from datetime import datetime, date
from monitoring.models import Campaign
from monitoring.serializers_all.billboard import MonitoringBillboardSerializer


class FlexibleDateField(serializers.DateField):
    """
    Custom date field that accepts both date and datetime formats
    """
    def to_internal_value(self, value):
        if isinstance(value, str):
            # Try parsing as datetime first
            parsed_datetime = parse_datetime(value)
            if parsed_datetime:
                return parsed_datetime.date()
            
            # Try parsing as date
            parsed_date = parse_date(value)
            if parsed_date:
                return parsed_date
            
            # Try parsing common date formats
            for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%d/%m/%Y', '%m/%d/%Y']:
                try:
                    return datetime.strptime(value, fmt).date()
                except ValueError:
                    continue
        
        return super().to_internal_value(value)


class MonitoringCampaignSerializer(serializers.ModelSerializer):
    """Base campaign serializer for monitoring app"""
    
    user = serializers.SerializerMethodField()
    created_by = serializers.SerializerMethodField()
    last_updated_by = serializers.SerializerMethodField()
    billboards = MonitoringBillboardSerializer(many=True, read_only=True)
    billboard_count = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    duration_days = serializers.ReadOnlyField()
    is_current = serializers.ReadOnlyField()
    is_future = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    total_visits = serializers.ReadOnlyField()
    start_date = FlexibleDateField()
    end_date = FlexibleDateField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'name', 'description', 'start_date', 'end_date',
            'monthly_visit', 'is_active', 'billboards', 'billboard_count', 'status',
            'duration_days', 'is_current', 'is_future', 'is_past', 'total_visits',
            'xlsx_data', 'created_at', 'updated_at', 'created_by', 'last_updated_by'
        ]
        read_only_fields = ('created_at', 'updated_at', 'user', 'created_by', 'last_updated_by')
    
    def get_user(self, obj):
        if obj.user:
            return {
                'id': obj.user.id,
                'username': obj.user.username,
                'email': obj.user.email
            }
        return None
    
    def get_created_by(self, obj):
        if obj.created_by:
            return {
                'id': obj.created_by.id,
                'username': obj.created_by.username,
                'email': obj.created_by.email
            }
        return None
    
    def get_last_updated_by(self, obj):
        if obj.last_updated_by:
            return {
                'id': obj.last_updated_by.id,
                'username': obj.last_updated_by.username,
                'email': obj.last_updated_by.email
            }
        return None


class MonitoringCampaignListSerializer(serializers.ModelSerializer):
    """Serializer for listing campaigns with basic information"""
    
    user = serializers.SerializerMethodField()
    status = serializers.CharField(read_only=True)
    billboard_count = serializers.IntegerField(read_only=True)
    duration_days = serializers.ReadOnlyField()
    is_current = serializers.ReadOnlyField()
    is_future = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    total_visits = serializers.ReadOnlyField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'status', 'is_active', 'billboard_count',
            'duration_days', 'is_current', 'is_future', 'is_past', 'total_visits',
            'created_at', 'updated_at'
        ]
    
    def get_user(self, obj):
        if obj.user:
            return {
                'id': obj.user.id,
                'username': obj.user.username,
                'email': obj.user.email
            }
        return None


class MonitoringCampaignCreateSerializer(serializers.ModelSerializer):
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
    
    # Date fields with flexible format support
    start_date = FlexibleDateField(help_text="Campaign start date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    end_date = FlexibleDateField(help_text="Campaign end date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    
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
            'monthly_visit', 'is_active', 'billboard_ids',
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
                        from authentication.models import Client,CustomUser
                        target_user = CustomUser.objects.get(id=Client.objects.get(id=self.initial_data['user_id']).user.id)
                    except Client.DoesNotExist:
                        raise serializers.ValidationError("Invalid user_id provided")
                elif current_user.groups.filter(name='client').exists():
                    # If current user is a client, they can only use their own billboards
                    target_user = current_user
                else:
                    # For other cases, use current user
                    target_user = current_user

                # Validate billboards exist and belong to target user
                from monitoring.models import Billboard
                existing_billboards = Billboard.objects.filter(id__in=value, user=target_user)
                if len(existing_billboards) != len(value):
                    # Get the missing billboard IDs for better error message
                    found_ids = set(existing_billboards.values_list('id', flat=True))
                    missing_ids = set(value) - found_ids
                    raise serializers.ValidationError(f"Billboard IDs {list(missing_ids)} are invalid or don't belong to user ID {target_user.id}")
        
        return value
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data
    
    @transaction.atomic
    def create(self, validated_data):
        """Create campaign with user tracking and XLSX data"""
        user_id = validated_data.pop('user_id', None)
        billboard_ids = validated_data.pop('billboard_ids', [])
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
                    from authentication.models import Client,CustomUser
                    campaign_user = CustomUser.objects.get(id=Client.objects.get(id=user_id).user.id)       
                except Client.DoesNotExist:
                    raise serializers.ValidationError(f"User with ID {user_id} not found")
            else:
                # Default to current user if no user_id provided
                raise serializers.ValidationError("User ID is required")
            # Set the user for the campaign
            validated_data['user'] = campaign_user
            validated_data['created_by'] = campaign_user
            validated_data['last_updated_by'] = campaign_user
        
        # Create the campaign
        campaign = super().create(validated_data)
        
        # Associate billboards if provided
        if billboard_ids:
            from monitoring.models import Billboard
            billboards = Billboard.objects.filter(id__in = billboard_ids,user = campaign_user)
            campaign.billboards.set(billboards)
        
        # Process XLSX data if provided
        if xlsx_base64_data:
            try:
                campaign.upload_xlsx_data(xlsx_base64_data, xlsx_compress, xlsx_quality)
            except Exception as e:
                # If XLSX processing fails, the transaction will be rolled back
                # due to the @transaction.atomic decorator
                raise serializers.ValidationError(f"Failed to process XLSX data: {str(e)}")
        
        return campaign
    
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


class MonitoringCampaignUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating campaigns"""
    
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True,
        help_text="List of billboard IDs to associate with this campaign"
    )
    
    # Date fields with flexible format support
    start_date = FlexibleDateField(help_text="Campaign start date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    end_date = FlexibleDateField(help_text="Campaign end date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    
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
            'monthly_visit', 'is_active', 'billboard_ids',
            'xlsx_base64_data', 'xlsx_compress', 'xlsx_quality'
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
                        from authentication.models import Client,CustomUser
                        target_user = CustomUser.objects.get(id=Client.objects.get(id=self.initial_data['user_id']).user.id)
                    except Client.DoesNotExist:
                        raise serializers.ValidationError("Invalid user_id provided")
                elif current_user.groups.filter(name='client').exists():
                    # If current user is a client, they can only use their own billboards
                    target_user = current_user
                else:
                    # For other cases, use current user
                    target_user = current_user
                
                # Validate billboards exist and belong to target user
                from monitoring.models import Billboard
                existing_billboards = Billboard.objects.filter(id__in=value, user=target_user)
                if len(existing_billboards) != len(value):
                    # Get the missing billboard IDs for better error message
                    found_ids = set(existing_billboards.values_list('id', flat=True))
                    missing_ids = set(value) - found_ids
                    raise serializers.ValidationError(f"Billboard IDs {list(missing_ids)} are invalid or don't belong to user ID {target_user.id}")
        
        return value
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data
    
    @transaction.atomic
    def update(self, instance, validated_data):
        """Update campaign with user tracking and XLSX data"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        
        # Extract billboard IDs and XLSX data
        billboard_ids = validated_data.pop('billboard_ids', None)
        xlsx_base64_data = validated_data.pop('xlsx_base64_data', None)
        xlsx_compress = validated_data.pop('xlsx_compress', True)
        xlsx_quality = validated_data.pop('xlsx_quality', 85)
        
        # Update the campaign
        campaign = super().update(instance, validated_data)
        
        # Update billboards if provided
        if billboard_ids is not None:
            from monitoring.models import Billboard
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            campaign.billboards.set(billboards)
        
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


class MonitoringCampaignPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates of campaigns"""
    
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True,
        help_text="List of billboard IDs to associate with this campaign"
    )
    
    # Date fields with flexible format support
    start_date = FlexibleDateField(required=False, help_text="Campaign start date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    end_date = FlexibleDateField(required=False, help_text="Campaign end date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format)")
    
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
            'monthly_visit', 'is_active', 'billboard_ids',
            'xlsx_base64_data', 'xlsx_compress', 'xlsx_quality'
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
                        from authentication.models import Client,CustomUser
                        target_user = CustomUser.objects.get(id=Client.objects.get(id=self.initial_data['user_id']).user.id)
                    except Client.DoesNotExist:
                        raise serializers.ValidationError("Invalid user_id provided")
                elif current_user.groups.filter(name='client').exists():
                    # If current user is a client, they can only use their own billboards
                    target_user = current_user
                else:
                    # For other cases, use current user
                    target_user = current_user
                
                # Validate billboards exist and belong to target user
                from monitoring.models import Billboard
                existing_billboards = Billboard.objects.filter(id__in=value, user=target_user)
                if len(existing_billboards) != len(value):
                    # Get the missing billboard IDs for better error message
                    found_ids = set(existing_billboards.values_list('id', flat=True))
                    missing_ids = set(value) - found_ids
                    raise serializers.ValidationError(f"Billboard IDs {list(missing_ids)} are invalid or don't belong to user ID {target_user.id}")
        
        return value
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data
    
    @transaction.atomic
    def update(self, instance, validated_data):
        """Update campaign with user tracking and XLSX data"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        
        # Extract billboard IDs and XLSX data
        billboard_ids = validated_data.pop('billboard_ids', None)
        xlsx_base64_data = validated_data.pop('xlsx_base64_data', None)
        xlsx_compress = validated_data.pop('xlsx_compress', True)
        xlsx_quality = validated_data.pop('xlsx_quality', 85)
        
        # Update the campaign
        campaign = super().update(instance, validated_data)
        
        # Update billboards if provided
        if billboard_ids is not None:
            from monitoring.models import Billboard
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            campaign.billboards.set(billboards)
        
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
                # If XLSX processing fails, the transaction will be rolled back
                # due to the @transaction.atomic decorator
                raise serializers.ValidationError(f"Failed to process XLSX data: {str(e)}")
        
        return campaign
    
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


class MonitoringCampaignFilterSerializer(serializers.Serializer):
    """Serializer for filtering campaigns"""
    
    name = serializers.CharField(required=False, help_text="Filter by campaign name")
    status = serializers.ChoiceField(
        choices=['active', 'upcoming', 'completed'],
        required=False,
        default='active',
        help_text="Filter by status (active, upcoming, completed)"
    )
    is_active = serializers.BooleanField(required=False, default=True, help_text="Filter by active status")
    start_date = serializers.DateField(required=False, help_text="Filter by start date")
    end_date = serializers.DateField(required=False, help_text="Filter by end date")
    has_billboards = serializers.BooleanField(required=False, help_text="Filter by whether campaign has billboards",default=True)


class MonitoringCampaignAddBillboardSerializer(serializers.Serializer):
    """Serializer for adding billboards to campaigns"""
    
    billboard_id = serializers.IntegerField(help_text="ID of the billboard to add")


class MonitoringCampaignRemoveBillboardSerializer(serializers.Serializer):
    """Serializer for removing billboards from campaigns"""
    
    billboard_id = serializers.IntegerField(help_text="ID of the billboard to remove")


class MonitoringCampaignDetailSerializer(serializers.ModelSerializer):
    """Detailed campaign serializer with billboard information"""
    
    user = serializers.SerializerMethodField()
    created_by = serializers.SerializerMethodField()
    last_updated_by = serializers.SerializerMethodField()
    status = serializers.CharField(read_only=True)
    billboard_count = serializers.IntegerField(read_only=True)
    billboards = MonitoringBillboardSerializer(many=True, read_only=True)
    duration_days = serializers.ReadOnlyField()
    is_current = serializers.ReadOnlyField()
    is_future = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    total_visits = serializers.ReadOnlyField()
    start_date = FlexibleDateField()
    end_date = FlexibleDateField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'user', 'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'status', 'is_active', 'billboard_count',
            'billboards', 'duration_days', 'is_current', 'is_future', 'is_past', 'total_visits',
            'xlsx_data', 'created_at', 'updated_at', 'created_by', 'last_updated_by'
        ]
    
    def get_user(self, obj):
        if obj.user:
            return {
                'id': obj.user.id,
                'username': obj.user.username,
                'email': obj.user.email
            }
        return None
    
    def get_created_by(self, obj):
        if obj.created_by:
            return {
                'id': obj.created_by.id,
                'username': obj.created_by.username,
                'email': obj.created_by.email
            }
        return None
    
    def get_last_updated_by(self, obj):
        if obj.last_updated_by:
            return {
                'id': obj.last_updated_by.id,
                'username': obj.last_updated_by.username,
                'email': obj.last_updated_by.email
            }
        return None


# XLSX Data Serializers
class MonitoringCampaignXlsxUploadSerializer(serializers.Serializer):
    """Serializer for uploading XLSX data to monitoring campaigns"""
    
    base64_data = serializers.CharField(
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    compress = serializers.BooleanField(
        default=True,
        help_text="Whether to compress the XLSX data"
    )
    quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        help_text="Compression quality for XLSX data (1-100)"
    )
    
    def validate_base64_data(self, value):
        """Validate XLSX base64 data"""
        if not value:
            raise serializers.ValidationError("Base64 data cannot be empty")
        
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
    
    def validate_quality(self, value):
        """Validate compression quality"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Quality must be between 1 and 100")
        return value


class MonitoringCampaignXlsxUpdateSerializer(serializers.Serializer):
    """Serializer for updating XLSX data in monitoring campaigns"""
    
    base64_data = serializers.CharField(
        help_text="Base64 encoded XLSX file data or JSON data"
    )
    compress = serializers.BooleanField(
        default=True,
        help_text="Whether to compress the XLSX data"
    )
    quality = serializers.IntegerField(
        min_value=1,
        max_value=100,
        default=85,
        help_text="Compression quality for XLSX data (1-100)"
    )
    
    def validate_base64_data(self, value):
        """Validate XLSX base64 data"""
        if not value:
            raise serializers.ValidationError("Base64 data cannot be empty")
        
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
    
    def validate_quality(self, value):
        """Validate compression quality"""
        if not 1 <= value <= 100:
            raise serializers.ValidationError("Quality must be between 1 and 100")
        return value


class MonitoringCampaignXlsxResponseSerializer(serializers.Serializer):
    """Serializer for XLSX operation responses"""
    
    success = serializers.BooleanField(help_text="Operation success status")
    message = serializers.CharField(help_text="Response message")
    compression_info = serializers.DictField(required=False, help_text="Compression information")
    upload_info = serializers.DictField(required=False, help_text="Upload information")
    update_history = serializers.DictField(required=False, help_text="Update history information") 