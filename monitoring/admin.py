from django.contrib import admin
from monitoring.models import *
from django.utils import timezone
from django.utils.html import format_html


class BillboardAdmin(admin.ModelAdmin):
    """Admin interface for Billboard model"""
    list_display = ['name', 'location_type', 'structure_type', 'face', 'is_active', 'condition_summary', 'image_count', 'created_at']
    list_filter = ['location_type', 'structure_type', 'face', 'is_active', 'created_at']
    search_fields = ['name', 'address', 'condition']
    readonly_fields = ['created_at', 'updated_at', 'image_count', 'primary_image']
    filter_horizontal = []
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'user', 'is_active', 'condition')
        }),
        ('Location & Structure', {
            'fields': ('location_type', 'structure_type', 'address', 'latitude', 'longitude')
        }),
        ('Physical Dimensions', {
            'fields': ('height_from_ground', 'panel_height', 'panel_width', 'angle', 'radius')
        }),
        ('Traffic & Visibility', {
            'fields': ('traffic_direction', 'face', 'facing_info', 'obstruction_info', 'angle_to_road')
        }),
        ('Road Information', {
            'fields': ('road_bearing', 'road_width', 'parallel_to_road_elevation')
        }),
        ('Features', {
            'fields': ('screen_resolution', 'has_sound', 'has_night_light', 'has_spot_light', 'has_back_light')
        }),
        ('Operating Info', {
            'fields': ('opt_hour_info', 'distance_of_closest_neighbor', 'total_neighbors')
        }),
        ('Zone Information', {
            'fields': ('observation_zone_info', 'visible_zone_info')
        }),
        ('Images', {
            'fields': ('images', 'image_count', 'primary_image'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'last_updated_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def condition_summary(self, obj):
        """Display condition summary"""
        if obj.condition:
            conditions = obj.conditions_list
            if len(conditions) > 2:
                return f"{', '.join(conditions[:2])} +{len(conditions)-2} more"
            return ', '.join(conditions)
        return "No conditions"
    condition_summary.short_description = "Conditions"
    
    def save_model(self, request, obj, form, change):
        """Set user fields on save"""
        if not change:  # Creating new object
            obj.created_by = request.user
        obj.last_updated_by = request.user
        super().save_model(request, obj, form, change)


class CampaignAdmin(admin.ModelAdmin):
    """Admin interface for Campaign model"""
    list_display = ['name', 'start_date', 'end_date', 'monthly_visit', 'status', 'billboard_count', 'is_active', 'created_at']
    list_filter = ['monthly_visit', 'is_active', 'start_date', 'end_date', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at', 'duration_days', 'duration_months', 'total_visits', 'status', 'billboard_count']
    filter_horizontal = ['billboards']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'user', 'is_active')
        }),
        ('Date Information', {
            'fields': ('start_date', 'end_date', 'monthly_visit')
        }),
        ('Calculated Fields', {
            'fields': ('duration_days', 'duration_months', 'total_visits', 'status', 'billboard_count'),
            'classes': ('collapse',)
        }),
        ('Billboards', {
            'fields': ('billboards',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'last_updated_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def status(self, obj):
        """Display status with color coding"""
        if obj.is_past:
            return format_html('<span style="color: #d9534f;">Completed</span>')
        elif obj.is_current:
            return format_html('<span style="color: #5cb85c;">Active</span>')
        elif obj.is_future:
            return format_html('<span style="color: #f0ad4e;">Upcoming</span>')
        return "Unknown"
    status.short_description = "Status"
    
    def save_model(self, request, obj, form, change):
        """Set user fields on save"""
        if not change:  # Creating new object
            obj.created_by = request.user
        obj.last_updated_by = request.user
        super().save_model(request, obj, form, change)


# Register admin models
admin.site.register(Billboard, BillboardAdmin)
admin.site.register(Campaign, CampaignAdmin)
