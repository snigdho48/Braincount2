from django.contrib import admin
from authentication.models import *
from django.contrib.auth.admin import UserAdmin


# Admin site configuration
admin.site.site_header = "Brain Count Backend"
admin.site.site_title = "Brain Count Backend"
admin.site.index_title = "Brain Count Backend"

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ('id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'groups', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined', 'username')
    readonly_fields = ('id', 'date_joined', 'last_login')
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )

class StuffAdmin(admin.ModelAdmin):
    model = Stuff
    list_display = ('id', 'uuid', 'user', 'phone_number', 'address', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'phone_number', 'address')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'uuid', 'created_at')
    
    fieldsets = (
        (None, {'fields': ('user',)}),
        ('Contact Information', {'fields': ('phone_number', 'address')}),
        ('System Information', {'fields': ('id', 'uuid', 'created_at'), 'classes': ('collapse',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('user', 'phone_number', 'address'),
        }),
    )

class ClientAdmin(admin.ModelAdmin):
    model = Client
    list_display = ('id', 'uuid', 'user', 'phone_number', 'address', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'phone_number', 'address')
    ordering = ('-created_at',)
    readonly_fields = ('id', 'uuid', 'created_at')
    
    fieldsets = (
        (None, {'fields': ('user',)}),
        ('Contact Information', {'fields': ('phone_number', 'address')}),
        ('System Information', {'fields': ('id', 'uuid', 'created_at'), 'classes': ('collapse',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('user', 'phone_number', 'address'),
        }),
    )

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Stuff, StuffAdmin)
admin.site.register(Client, ClientAdmin)
