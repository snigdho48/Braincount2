from rest_framework import serializers
from monitoring.models import Campaign, Billboard
from authentication.models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class BillboardSerializer(serializers.ModelSerializer):
    """Simplified Billboard serializer for campaign relationships"""
    class Meta:
        model = Billboard
        fields = ['id', 'name', 'location_type', 'structure_type', 'is_active', 'condition']


class CampaignSerializer(serializers.ModelSerializer):
    """Main Campaign serializer"""
    user = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    last_updated_by = UserSerializer(read_only=True)
    billboards = BillboardSerializer(many=True, read_only=True)
    duration_days = serializers.ReadOnlyField()
    duration_months = serializers.ReadOnlyField()
    total_visits = serializers.ReadOnlyField()
    is_current = serializers.ReadOnlyField()
    is_future = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    billboard_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'name', 'description', 'start_date', 'end_date', 'monthly_visit',
            'billboards', 'billboard_count', 'duration_days', 'duration_months', 'total_visits',
            'is_current', 'is_future', 'is_past', 'status', 'is_active',
            'created_at', 'updated_at', 'user', 'created_by', 'last_updated_by'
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
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("End date must be after start date.")
        
        return data
    
    def create(self, validated_data):
        """Create a new campaign with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['created_by'] = request.user
            validated_data['last_updated_by'] = request.user
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Update campaign with user tracking"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['last_updated_by'] = request.user
        return super().update(instance, validated_data)


class CampaignListSerializer(serializers.ModelSerializer):
    """Simplified serializer for campaign lists"""
    user = UserSerializer(read_only=True)
    billboard_count = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    monthly_visit_display = serializers.CharField(source='get_monthly_visit_display', read_only=True)
    
    class Meta:
        model = Campaign
        fields = [
            'id', 'name', 'start_date', 'end_date', 'monthly_visit', 'monthly_visit_display',
            'billboard_count', 'status', 'is_active', 'created_at', 'user'
        ]


class CampaignCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new campaigns"""
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
        help_text="List of billboard IDs to associate with this campaign"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 'monthly_visit',
            'billboard_ids'
        ]
    
    def validate_billboard_ids(self, value):
        """Validate billboard IDs"""
        if value:
            # Check if all billboards exist
            existing_billboards = Billboard.objects.filter(id__in=value)
            if len(existing_billboards) != len(value):
                raise serializers.ValidationError("One or more billboard IDs do not exist.")
        return value
    
    def create(self, validated_data):
        """Create campaign with billboard associations"""
        billboard_ids = validated_data.pop('billboard_ids', [])
        
        # Create campaign
        campaign = Campaign.objects.create(**validated_data)
        
        # Add billboards
        if billboard_ids:
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            campaign.billboards.set(billboards)
        
        return campaign


class CampaignUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating campaigns"""
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="List of billboard IDs to associate with this campaign (replaces existing)"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 'monthly_visit',
            'is_active', 'billboard_ids'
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
            # Check if all billboards exist
            existing_billboards = Billboard.objects.filter(id__in=value)
            if len(existing_billboards) != len(value):
                raise serializers.ValidationError("One or more billboard IDs do not exist.")
        return value
    
    def update(self, instance, validated_data):
        """Update campaign with billboard associations"""
        billboard_ids = validated_data.pop('billboard_ids', None)
        
        # Update campaign fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update billboards if provided
        if billboard_ids is not None:
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            instance.billboards.set(billboards)
        
        instance.save()
        return instance


class CampaignPartialUpdateSerializer(serializers.ModelSerializer):
    """Serializer for partial updates"""
    billboard_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="List of billboard IDs to add to this campaign"
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'start_date', 'end_date', 'monthly_visit',
            'is_active', 'billboard_ids'
        ]
    
    def validate_billboard_ids(self, value):
        """Validate billboard IDs"""
        if value:
            # Check if all billboards exist
            existing_billboards = Billboard.objects.filter(id__in=value)
            if len(existing_billboards) != len(value):
                raise serializers.ValidationError("One or more billboard IDs do not exist.")
        return value
    
    def update(self, instance, validated_data):
        """Update campaign with billboard additions"""
        billboard_ids = validated_data.pop('billboard_ids', None)
        
        # Update campaign fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Add billboards if provided
        if billboard_ids is not None:
            billboards = Billboard.objects.filter(id__in=billboard_ids)
            instance.billboards.add(*billboards)
        
        instance.save()
        return instance


class CampaignAddBillboardSerializer(serializers.Serializer):
    """Serializer for adding billboards to campaign"""
    billboard_id = serializers.IntegerField(
        help_text="ID of the billboard to add to the campaign"
    )
    
    def validate_billboard_id(self, value):
        """Validate billboard ID"""
        try:
            Billboard.objects.get(id=value)
        except Billboard.DoesNotExist:
            raise serializers.ValidationError("Billboard with this ID does not exist.")
        return value


class CampaignRemoveBillboardSerializer(serializers.Serializer):
    """Serializer for removing billboards from campaign"""
    billboard_id = serializers.IntegerField(
        help_text="ID of the billboard to remove from the campaign"
    )
    
    def validate_billboard_id(self, value):
        """Validate billboard ID"""
        try:
            Billboard.objects.get(id=value)
        except Billboard.DoesNotExist:
            raise serializers.ValidationError("Billboard with this ID does not exist.")
        return value


class CampaignFilterSerializer(serializers.Serializer):
    """Serializer for filtering campaigns"""
    name = serializers.CharField(required=False)
    status = serializers.ChoiceField(
        choices=[('active', 'Active'), ('upcoming', 'Upcoming'), ('completed', 'Completed')],
        required=False
    )
    monthly_visit = serializers.IntegerField(required=False)
    is_active = serializers.BooleanField(required=False)
    start_date_after = serializers.DateField(required=False)
    start_date_before = serializers.DateField(required=False)
    end_date_after = serializers.DateField(required=False)
    end_date_before = serializers.DateField(required=False)
    created_after = serializers.DateTimeField(required=False)
    created_before = serializers.DateTimeField(required=False)
    has_billboards = serializers.BooleanField(required=False) 