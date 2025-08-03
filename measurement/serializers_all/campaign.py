from rest_framework import serializers
from measurement.models import Campaign, Billboard
from measurement.serializers_all.billboard import BillboardListSerializer, MeasurementUserSerializer
from django.utils import timezone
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
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'xlsx_data', 'billboard_ids'
        ]
    
    def validate_billboard_ids(self, value):
        """Validate billboard IDs"""
        if value:
            # Check if all billboards exist and belong to the user
            request = self.context.get('request')
            if request and hasattr(request, 'user'):
                user = request.user
                if user.is_superuser or user.is_staff:
                    # Admin can use any billboards
                    existing_billboards = Billboard.objects.filter(id__in=value)
                else:
                    # Regular users can only use their own billboards
                    existing_billboards = Billboard.objects.filter(id__in=value, user=user)
                
                existing_ids = set(existing_billboards.values_list('id', flat=True))
                invalid_ids = set(value) - existing_ids
                
                if invalid_ids:
                    raise serializers.ValidationError(f"Invalid billboard IDs: {invalid_ids}")
        
        return value
    
    def create(self, validated_data):
        """Create campaign and associate billboards"""
        billboard_ids = validated_data.pop('billboard_ids', [])
        
        # Create the campaign
        campaign = super().create(validated_data)
        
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
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'xlsx_data', 'billboard_ids'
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
            # Check if all billboards exist and belong to the user
            request = self.context.get('request')
            if request and hasattr(request, 'user'):
                user = request.user
                if user.is_superuser or user.is_staff:
                    # Admin can use any billboards
                    existing_billboards = Billboard.objects.filter(id__in=value)
                else:
                    # Regular users can only use their own billboards
                    existing_billboards = Billboard.objects.filter(id__in=value, user=user)
                
                existing_ids = set(existing_billboards.values_list('id', flat=True))
                invalid_ids = set(value) - existing_ids
                
                if invalid_ids:
                    raise serializers.ValidationError(f"Invalid billboard IDs: {invalid_ids}")
        
        return value
    
    def update(self, instance, validated_data):
        """Update campaign and billboard associations"""
        billboard_ids = validated_data.pop('billboard_ids', None)
        
        # Update the campaign
        campaign = super().update(instance, validated_data)
        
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
    is_active = serializers.BooleanField(required=False)
    has_billboards = serializers.BooleanField(required=False)


class CampaignPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates of campaigns"""
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'is_active', 'status', 'xlsx_data'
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
        """Update campaign with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        return super().update(instance, validated_data)


 