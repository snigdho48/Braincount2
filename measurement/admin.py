from django.contrib import admin
from measurement.models import Billboard, Campaign
from django.utils.html import mark_safe
# Register your models here.

@admin.register(Billboard)
class BillboardAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'location_type', 'structure_type', 'face', 'panel_area', 
        'height_from_ground', 'image_count', 'is_active', 'created_at'
    )
    list_filter = (
        'location_type', 'structure_type', 'traffic_direction', 'face',
        'is_active', 'has_sound', 'has_night_light', 'has_spot_light', 
        'has_back_light', 'created_at'
    )
    search_fields = ('name', 'address', 'facing_info')
    readonly_fields = (
        'id', 'created_at', 'updated_at', 'created_by', 'last_updated_by',
        'panel_area', 'visibility_zone_area', 'images_preview'
    )
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'is_active', 'created_by', 'last_updated_by')
        }),
        ('Physical Dimensions', {
            'fields': ('height_from_ground', 'panel_height', 'panel_width', 'panel_area')
        }),
        ('Location & Positioning', {
            'fields': ('angle', 'radius', 'location_type', 'traffic_direction', 'face', 'visibility_zone_area')
        }),
        ('Facing & Visibility', {
            'fields': ('facing_info', 'obstruction_info', 'angle_to_road')
        }),
        ('Road Information', {
            'fields': ('road_bearing', 'road_width', 'parallel_to_road_elevation')
        }),
        ('Structure & Technology', {
            'fields': ('structure_type', 'screen_resolution')
        }),
        ('Lighting Features', {
            'fields': ('has_sound', 'has_night_light', 'has_spot_light', 'has_back_light')
        }),
        ('Operating Information', {
            'fields': ('opt_hour_info',)
        }),
        ('Neighbor Information', {
            'fields': ('distance_of_closest_neighbor', 'total_neighbors')
        }),
        ('Zone Information', {
            'fields': ('observation_zone_info', 'visible_zone_info')
        }),
        ('Geographic Information', {
            'fields': ('latitude', 'longitude', 'address')
        }),

        ('Images', {
            'fields': ('images', 'images_preview')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """Override save to track user changes"""
        if not change:  # Creating new object
            obj.created_by = request.user
        obj.last_updated_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related('created_by', 'last_updated_by')
    
    def image_count(self, obj):
        """Display image count"""
        return obj.image_count
    image_count.short_description = 'Images'
    
    def images_preview(self, obj):
        """Display images preview in admin"""
        if obj.images:
            html = []
            for i, image in enumerate(obj.images[:3]):  # Show first 3 images
                url = image.get('url', '')
                caption = image.get('caption', f'Image {i+1}')
                is_primary = ' (Primary)' if image.get('is_primary', False) else ''
                html.append(f'<div style="margin-bottom: 10px;"><strong>{caption}{is_primary}</strong><br>')
                if url:
                    html.append(f'<img src="{url}" style="max-height: 80px; max-width: 80px; border: 1px solid #ccc;" />')
                html.append('</div>')
            return mark_safe(''.join(html))
        return "No images"
    images_preview.short_description = 'Images Preview'


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'start_date', 'end_date', 'billboard_count', 
        'active_billboard_count', 'is_active', 'is_running', 'created_at'
    )
    list_filter = (
        'is_active', 'start_date', 'end_date', 'created_at'
    )
    search_fields = ('name', 'description')
    readonly_fields = (
        'id', 'created_at', 'updated_at', 'created_by', 'last_updated_by',
        'billboard_count', 'active_billboard_count', 'is_running', 
        'is_upcoming', 'is_completed', 'duration_days'
    )
    ordering = ('-created_at',)
    filter_horizontal = ('billboards',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'is_active', 'created_by', 'last_updated_by')
        }),
        ('Date Information', {
            'fields': ('start_date', 'end_date', 'duration_days')
        }),
        ('Status Information', {
            'fields': ('is_running', 'is_upcoming', 'is_completed')
        }),
        ('Billboard Association', {
            'fields': ('billboards', 'billboard_count', 'active_billboard_count','xlsx_data')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        """Override save to track user changes"""
        if not change:  # Creating new object
            obj.created_by = request.user
        obj.last_updated_by = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        """Optimize queryset with select_related and prefetch_related"""
        return super().get_queryset(request).select_related('created_by', 'last_updated_by').prefetch_related('billboards')
    
    def billboard_count(self, obj):
        """Display billboard count"""
        return obj.billboard_count
    billboard_count.short_description = 'Billboards'
    
    def active_billboard_count(self, obj):
        """Display active billboard count"""
        return obj.active_billboard_count
    active_billboard_count.short_description = 'Active Billboards'
    
    def is_running(self, obj):
        """Display if campaign is running"""
        return obj.is_running
    is_running.boolean = True
    is_running.short_description = 'Running'
