from rest_framework import serializers


class DateImpressionSerializer(serializers.Serializer):
    date = serializers.CharField(help_text="Date in YYYY-MM-DD format")
    impressions = serializers.IntegerField(help_text="Number of impressions for this date")


class TimeSlotImpressionSerializer(serializers.Serializer):
    time_slot = serializers.CharField(help_text="Time slot (early_morning, morning, noon, evening)")
    impressions = serializers.IntegerField(help_text="Number of impressions for this time slot")


class DivisionImpressionSerializer(serializers.Serializer):
    division = serializers.CharField(help_text="Bangladesh division name")
    impressions = serializers.IntegerField(help_text="Number of impressions for this division")


class LocationTypeImpressionSerializer(serializers.Serializer):
    location_type = serializers.CharField(help_text="Location type (rural, city, megacity, highway)")
    impressions = serializers.IntegerField(help_text="Number of impressions for this location type")


class BillboardImpressionSerializer(serializers.Serializer):
    billboard = serializers.DictField(help_text="Billboard details")
    impressions = serializers.IntegerField(help_text="Number of impressions for this billboard")


class ReportResponseSerializer(serializers.Serializer):
    campaign_id = serializers.IntegerField(help_text="Campaign ID")
    total_assets = serializers.IntegerField(help_text="Total number of billboards in campaign")
    total_impressions = serializers.IntegerField(help_text="Total impressions")
    total_reach = serializers.IntegerField(help_text="Calculated reach")
    billboards_details = serializers.ListField(help_text="List of billboard details with impressions")
    date_wise_impressions = DateImpressionSerializer(many=True, help_text="Date-wise impression data")
    time_slot_wise_impressions = TimeSlotImpressionSerializer(many=True, help_text="Time slot-wise impression data")
    division_wise_impressions = DivisionImpressionSerializer(many=True, help_text="Division-wise impression data")
    location_type_wise_impressions = LocationTypeImpressionSerializer(many=True, help_text="Location type-wise impression data")
    billboard_wise_impressions = BillboardImpressionSerializer(many=True, help_text="Billboard-wise impression data")


class WeekImpressionSerializer(serializers.Serializer):
    day = serializers.CharField(help_text="Day of the week (e.g., Monday, Tuesday)")
    impressions = serializers.IntegerField(help_text="Number of impressions for this day")


class DivisionImpressionSerializer(serializers.Serializer):
    division = serializers.CharField(help_text="Bangladesh division name")
    impressions = serializers.IntegerField(help_text="Number of impressions for this division")


class BillboardLocationSerializer(serializers.Serializer):
    latitude = serializers.FloatField(help_text="Billboard latitude coordinate")
    longitude = serializers.FloatField(help_text="Billboard longitude coordinate")
    name = serializers.CharField(help_text="Billboard name")


class WeekWiseImpressionSerializer(serializers.Serializer):
    current = WeekImpressionSerializer(many=True, help_text="Current week impressions")
    previous = WeekImpressionSerializer(many=True, help_text="Previous week impressions")


class DivisionWiseImpressionSerializer(serializers.Serializer):
    current = DivisionImpressionSerializer(many=True, help_text="Current week division impressions")
    previous = DivisionImpressionSerializer(many=True, help_text="Previous week division impressions")


class BillboardTypeWiseDataSerializer(serializers.Serializer):
    static = DivisionImpressionSerializer(many=True, help_text="Static billboard impressions")
    digital = DivisionImpressionSerializer(many=True, help_text="Digital billboard impressions")


class DashboardResponseSerializer(serializers.Serializer):
    total_order = serializers.IntegerField(help_text="Total number of orders")
    total_campaign = serializers.IntegerField(help_text="Total number of campaigns")
    total_assets = serializers.IntegerField(help_text="Total number of billboards")
    active_assets = serializers.IntegerField(help_text="Number of active billboards")
    inactive_assets = serializers.IntegerField(help_text="Number of inactive billboards")
    active_orders = serializers.IntegerField(help_text="Number of active orders")
    total_impressions = serializers.IntegerField(help_text="Total impressions across both weeks")
    total_reach = serializers.IntegerField(help_text="Calculated reach (85% of total impressions)")
    week_wise_impression = WeekWiseImpressionSerializer(help_text="Week-wise impression data")
    division_wise_impression = DivisionWiseImpressionSerializer(help_text="Division-wise impression data")
    campaign = serializers.ListField(help_text="List of campaigns")
    billboards_location = BillboardLocationSerializer(many=True, help_text="Billboard location data")
    billboard_type_wise_data = BillboardTypeWiseDataSerializer(help_text="Billboard type-wise data") 