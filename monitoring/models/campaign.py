from django.db import models
from django.utils import timezone
from authentication.models import CustomUser
from shared.constants import MONTHLY_VISIT_CHOICES

class Campaign(models.Model):
    """
    Campaign model for monitoring app
    """
    
    # Monthly visit choices

    
    # Basic Information
    name = models.CharField(max_length=255, unique=True, help_text="Campaign name")
    description = models.TextField(blank=True, help_text="Campaign description")
    
    # Date Information
    start_date = models.DateField(help_text="Campaign start date")
    end_date = models.DateField(help_text="Campaign end date")
    
    # Visit Information
    monthly_visit = models.IntegerField(
        choices=MONTHLY_VISIT_CHOICES,
        default=1,
        help_text="Number of visits per month"
    )
    
    # Billboard Relationship
    billboards = models.ManyToManyField(
        'monitoring.Billboard',
        related_name='campaigns',
        blank=True,
        help_text="List of billboards associated with this campaign"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    # User ownership
    user = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='monitoring_campaigns'
    )
    created_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='monitoring_created_campaigns'
    )
    last_updated_by = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='monitoring_updated_campaigns'
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Monitoring Campaign"
        verbose_name_plural = "Monitoring Campaigns"
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['start_date']),
            models.Index(fields=['end_date']),
            models.Index(fields=['monthly_visit']),
            models.Index(fields=['is_active']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.start_date} to {self.end_date})"
    
    @property
    def duration_days(self):
        """Calculate campaign duration in days"""
        return (self.end_date - self.start_date).days
    
    @property
    def duration_months(self):
        """Calculate campaign duration in months (approximate)"""
        return self.duration_days // 30
    
    @property
    def total_visits(self):
        """Calculate total visits for the campaign"""
        months = self.duration_months
        return months * self.monthly_visit
    
    @property
    def is_current(self):
        """Check if campaign is currently active"""
        today = timezone.now().date()
        return self.start_date <= today <= self.end_date
    
    @property
    def is_future(self):
        """Check if campaign is in the future"""
        today = timezone.now().date()
        return self.start_date > today
    
    @property
    def is_past(self):
        """Check if campaign is in the past"""
        today = timezone.now().date()
        return self.end_date < today
    
    @property
    def status(self):
        """Get campaign status"""
        if self.is_past:
            return "completed"
        elif self.is_current:
            return "active"
        elif self.is_future:
            return "upcoming"
        else:
            return "unknown"
    
    @property
    def billboard_count(self):
        """Get number of billboards in this campaign"""
        return self.billboards.count()
    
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
    
    def get_billboards_by_location(self, location_type):
        """Get billboards filtered by location type"""
        return self.billboards.filter(location_type=location_type)
    
    def get_billboards_by_structure(self, structure_type):
        """Get billboards filtered by structure type"""
        return self.billboards.filter(structure_type=structure_type)
    
    def get_active_billboards(self):
        """Get only active billboards"""
        return self.billboards.filter(is_active=True)
    
    def get_billboards_by_condition(self, condition):
        """Get billboards filtered by condition"""
        return self.billboards.filter(condition__icontains=condition) 