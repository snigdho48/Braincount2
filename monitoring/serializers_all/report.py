from rest_framework import serializers
from monitoring.serializers_all.billboard import MonitoringBillboardListSerializer


class DivisionCountSerializer(serializers.Serializer):
    """Serializer for division count data"""
    division = serializers.CharField(help_text="Bangladesh division name")
    count = serializers.IntegerField(help_text="Number of billboards in this division")


class GoodVsBadSerializer(serializers.Serializer):
    """Serializer for good vs bad division data"""
    good = DivisionCountSerializer(many=True, help_text="Good condition billboards by division")
    bad = DivisionCountSerializer(many=True, help_text="Bad condition billboards by division")


class IssueListSerializer(serializers.Serializer):
    """Serializer for issue list data"""
    colour = serializers.IntegerField(required=False, help_text="Number of colour-related issues")
    structure = serializers.IntegerField(required=False, help_text="Number of structure-related issues")
    lighting = serializers.IntegerField(required=False, help_text="Number of lighting-related issues")
    damage = serializers.IntegerField(required=False, help_text="Number of damage-related issues")
    maintenance = serializers.IntegerField(required=False, help_text="Number of maintenance-related issues")
    obstruction = serializers.IntegerField(required=False, help_text="Number of obstruction-related issues")
    visibility = serializers.IntegerField(required=False, help_text="Number of visibility-related issues")
    access = serializers.IntegerField(required=False, help_text="Number of access-related issues")


class MonitoringReportResponseSerializer(serializers.Serializer):
    """Serializer for monitoring report response"""
    campaign_id = serializers.IntegerField(help_text="Campaign identifier")
    campaign_name = serializers.CharField(help_text="Name of the campaign")
    total_billboard = serializers.IntegerField(help_text="Total number of billboards in campaign")
    visited_billboard = serializers.IntegerField(help_text="Number of billboards visited")
    in_progress = serializers.IntegerField(help_text="Number of billboards in progress")
    good_condition = serializers.IntegerField(help_text="Number of billboards in good condition")
    bad_condition = serializers.IntegerField(help_text="Number of billboards in bad condition")
    visit_needed = serializers.IntegerField(help_text="Number of billboards that need visits")
    good_vs_bad = GoodVsBadSerializer(help_text="Division-wise good vs bad billboard counts")
    division_list = serializers.ListField(
        child=serializers.CharField(),
        help_text="List of all Bangladesh divisions"
    )
    issue_list = IssueListSerializer(help_text="Breakdown of issues by type")
    billboards = MonitoringBillboardListSerializer(many=True, help_text="List of campaign billboards") 