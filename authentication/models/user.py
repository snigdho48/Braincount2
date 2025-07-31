import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils import timezone
import pytz


def get_current_time():
    return timezone.now().astimezone(pytz.timezone('Asia/Dhaka'))
# Create your models here.


class CustomUser(AbstractUser):
    id = models.AutoField(primary_key=True, editable=False)  # Unique primary key
    username = models.CharField(max_length=150, unique=True)  # Must be unique for USERNAME_FIELD
    email = models.EmailField(blank=True, null=True)  # Not unique
    USERNAME_FIELD = 'username'  # Authenticate using username
    REQUIRED_FIELDS = []  # No additional required fields

    # Add related_name to resolve reverse accessor conflicts
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='custom_user_set',
        related_query_name='custom_user',
    )

    def __str__(self):
        return self.username
    
class Stuff(models.Model):
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(
        default=uuid.uuid4, editable=False, primary_key=False, unique=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='stuff', null=True, blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(default=get_current_time,editable=False)
   

    def __str__(self):
        return self.user.username if self.user else str(self.uuid)
    
class Client(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='client', null=True, blank=True)
    uuid = models.UUIDField(
        default=uuid.uuid4, editable=False, primary_key=False, unique=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=11, blank=True, null=True)
    created_at = models.DateTimeField(default=get_current_time,editable=False)
    def __str__(self):
        return self.user.username if self.user else str(self.uuid) 