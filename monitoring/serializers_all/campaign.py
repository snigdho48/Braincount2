from rest_framework import serializers
from monitoring.models import Campaign
from monitoring.serializers_all.billboard import MonitoringBillboardSerializer


class MonitoringCampaignSerializer(serializers.ModelSerializer):
    """Base campaign serializer for monitoring app"""
    
    class Meta:
        model = Campaign
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'user', 'created_by', 'last_updated_by')


class MonitoringCampaignListSerializer(serializers.ModelSerializer):
    """Serializer for listing campaigns with basic information"""
    
    status = serializers.CharField(read_only=True)
    billboard_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'status', 'is_active', 'billboard_count',
            'created_at', 'updated_at'
        ]


class MonitoringCampaignCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new campaigns"""
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'is_active'
        ]
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data


class MonitoringCampaignUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating campaigns"""
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'is_active'
        ]
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data


class MonitoringCampaignPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates of campaigns"""
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'is_active'
        ]
    
    def validate(self, data):
        """Validate campaign data"""
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date")
        
        return data


class MonitoringCampaignFilterSerializer(serializers.Serializer):
    """Serializer for filtering campaigns"""
    
    name = serializers.CharField(required=False, help_text="Filter by campaign name")
    status = serializers.ChoiceField(
        choices=['active', 'upcoming', 'completed'],
        required=False,
        help_text="Filter by status (active, upcoming, completed)"
    )
    is_active = serializers.BooleanField(required=False, help_text="Filter by active status")
    start_date = serializers.DateField(required=False, help_text="Filter by start date")
    end_date = serializers.DateField(required=False, help_text="Filter by end date")
    has_billboards = serializers.BooleanField(required=False, help_text="Filter by whether campaign has billboards")


class MonitoringCampaignAddBillboardSerializer(serializers.Serializer):
    """Serializer for adding billboards to campaigns"""
    
    billboard_id = serializers.IntegerField(help_text="ID of the billboard to add")


class MonitoringCampaignRemoveBillboardSerializer(serializers.Serializer):
    """Serializer for removing billboards from campaigns"""
    
    billboard_id = serializers.IntegerField(help_text="ID of the billboard to remove")


class MonitoringCampaignDetailSerializer(serializers.ModelSerializer):
    """Detailed campaign serializer with billboard information"""
    
    status = serializers.CharField(read_only=True)
    billboard_count = serializers.IntegerField(read_only=True)
    billboards = MonitoringBillboardSerializer(many=True, read_only=True)
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'name', 'description', 'start_date', 'end_date', 
            'monthly_visit', 'status', 'is_active', 'billboard_count',
            'billboards', 'created_at', 'updated_at'
        ] 