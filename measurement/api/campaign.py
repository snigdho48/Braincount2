from django.db import models
from django.utils import timezone
from measurement.models import CustomUser, Billboard


class Campaign(models.Model):
    """
    Campaign model for managing advertising campaigns
    """
    
    # Status choices
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('rejected', 'Rejected'),
        ('under_review', 'Under Review'),
    ]
    
    # User ownership
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=True, blank=True)
    
    # Basic Information
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, help_text="Campaign description")
    
    # Date Information
    start_date = models.DateTimeField(help_text="Campaign start date and time")
    end_date = models.DateTimeField(help_text="Campaign end date and time")
    
    # Status and Active State
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='under_review',
        help_text="Campaign status"
    )
    is_active = models.BooleanField(default=True)
    
    # XLSX Data
    xlsx_data = models.JSONField(
        null=True, 
        blank=True, 
        help_text="JSON data from uploaded XLSX file"
    )
    
    # Billboard Association
    billboards = models.ManyToManyField(
        Billboard, 
        related_name='campaigns',
        blank=True,
        help_text="Billboards associated with this campaign"
    )
    
    # Status and Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Metadata
    created_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='created_campaigns'
    )
    last_updated_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='updated_campaigns'
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Campaign"
        verbose_name_plural = "Campaigns"
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['start_date']),
            models.Index(fields=['end_date']),
            models.Index(fields=['is_active']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.start_date.date()} - {self.end_date.date()})"
    
    @property
    def is_running(self):
        """Check if campaign is currently running"""
        now = timezone.now()
        return self.start_date <= now <= self.end_date and self.is_active
    
    @property
    def is_upcoming(self):
        """Check if campaign is upcoming"""
        now = timezone.now()
        return self.start_date > now and self.is_active
    
    @property
    def is_completed(self):
        """Check if campaign is completed"""
        now = timezone.now()
        return self.end_date < now
    
    def update_active_status(self):
        """Auto-update status based on end date"""
        now = timezone.now()
        if self.end_date < now and self.status == 'active':
            self.status = 'inactive'
            self.save(update_fields=['status', 'updated_at'])
            return True
        return False
    
    @classmethod
    def update_all_active_status(cls):
        """Update status for all expired active campaigns"""
        now = timezone.now()
        updated_count = cls.objects.filter(
            end_date__lt=now,
            status='active'
        ).update(status='inactive', updated_at=now)
        return updated_count
    
    @property
    def duration_days(self):
        """Calculate campaign duration in days"""
        return (self.end_date - self.start_date).days
    
    @property
    def billboard_count(self):
        """Get the number of billboards in this campaign"""
        return self.billboards.count()
    
    @property
    def total_billboard_count(self):
        """Get the total number of billboards in this campaign"""
        return self.billboards.count()
    
    @property
    def active_billboard_count(self):
        """Get the number of active billboards in this campaign"""
        return self.billboards.filter(is_active=True).count()
    
    def add_billboard(self, billboard):
        """Add a billboard to the campaign"""
        if billboard not in self.billboards.all():
            self.billboards.add(billboard)
            return True
        return False
    
    def remove_billboard(self, billboard):
        """Remove a billboard from the campaign"""
        if billboard in self.billboards.all():
            self.billboards.remove(billboard)
            return True
        return False
    
    def get_billboards_by_location_type(self, location_type):
        """Get billboards filtered by location type"""
        return self.billboards.filter(location_type=location_type)
    
    def get_billboards_by_structure_type(self, structure_type):
        """Get billboards filtered by structure type"""
        return self.billboards.filter(structure_type=structure_type) 