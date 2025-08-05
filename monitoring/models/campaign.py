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
    
    # XLSX Data Storage
    xlsx_data = models.JSONField(
        null=True, 
        blank=True, 
        help_text="Stored XLSX data as JSON with compression metadata"
    )
    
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
    
    def upload_xlsx_data(self, base64_data, compress=True, quality=85):
        """
        Upload and process XLSX data from base64 string with compression
        
        Args:
            base64_data (str): Base64 encoded XLSX file data
            compress (bool): Whether to compress the data
            quality (int): Compression quality (1-100)
        
        Returns:
            dict: Processed and stored data
        """
        import base64
        import json
        import gzip
        import zlib
        import io
        import pandas as pd
        
        try:
            # Validate input
            if not base64_data or not isinstance(base64_data, str):
                raise ValueError("Invalid base64_data: must be a non-empty string")
            
            # Clean the base64 data
            base64_data = base64_data.strip()
            
            # Handle different data URL formats
            if base64_data.startswith('data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,'):
                base64_data = base64_data.split(',')[1]
            elif base64_data.startswith('data:application/json;base64,'):
                base64_data = base64_data.split(',')[1]
            
            # Validate base64 format
            try:
                # Test if it's valid base64
                base64.b64decode(base64_data)
            except Exception as e:
                raise ValueError(f"Invalid base64 format: {str(e)}")
            
            # Decode base64 to bytes
            decoded_bytes = base64.b64decode(base64_data)
            
            # Check if decoded data is empty
            if not decoded_bytes:
                raise ValueError("Decoded base64 data is empty")
            
            # Try to read as XLSX file first
            try:
                # Read XLSX file using pandas
                xlsx_file = io.BytesIO(decoded_bytes)
                df = pd.read_excel(xlsx_file, engine='openpyxl')
                
                # Convert DataFrame to JSON-serializable format
                data = {
                    'sheets': {},
                    'metadata': {
                        'total_rows': len(df),
                        'total_columns': len(df.columns),
                        'columns': df.columns.tolist(),
                        'file_type': 'xlsx'
                    }
                }
                
                # Convert DataFrame to records (list of dictionaries)
                data['sheets']['Sheet1'] = df.to_dict('records')
                
            except Exception as xlsx_error:
                # If XLSX reading fails, try to decode as JSON
                try:
                    # Try different encodings with better error handling
                    encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                    json_string = None
                    used_encoding = None
                    
                    for encoding in encodings_to_try:
                        try:
                            json_string = decoded_bytes.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            continue
                    
                    if json_string is None:
                        # If all encodings fail, try to decode with error handling
                        try:
                            json_string = decoded_bytes.decode('utf-8', errors='replace')
                            used_encoding = 'utf-8 (with error replacement)'
                        except Exception as e:
                            raise ValueError(f"Unable to decode base64 data with any supported encoding. Error: {str(e)}")
                    
                    # Validate JSON format
                    try:
                        data = json.loads(json_string)
                    except json.JSONDecodeError as e:
                        raise ValueError(f"Invalid JSON format: {str(e)}. Used encoding: {used_encoding}")
                        
                except Exception as json_error:
                    raise ValueError(f"Failed to process data as XLSX file: {str(xlsx_error)}. Also failed to process as JSON: {str(json_error)}")
            
            # Compress if requested
            if compress:
                # Convert to JSON string for compression
                json_bytes = json.dumps(data, separators=(',', ':')).encode('utf-8')
                
                # Use gzip compression
                compressed_data = gzip.compress(json_bytes, compresslevel=min(9, max(1, quality // 10)))
                
                # Store compressed data as base64
                compressed_base64 = base64.b64encode(compressed_data).decode('utf-8')
                
                # Store only compressed data
                self.xlsx_data = {
                    'compressed_data': compressed_base64,
                    'compression_info': {
                        'compressed': True,
                        'original_size': len(json_bytes),
                        'compressed_size': len(compressed_data),
                        'compression_ratio': round(len(compressed_data) / len(json_bytes) * 100, 2),
                        'quality': quality,
                        'compression_type': 'gzip'
                    },
                    'upload_info': {
                        'uploaded_at': timezone.now().isoformat(),
                        'data_type': 'xlsx_json'
                    }
                }
            else:
                # Store uncompressed data
                self.xlsx_data = {
                    'original_data': data,
                    'compression_info': {
                        'compressed': False,
                        'original_size': len(json.dumps(data, separators=(',', ':')).encode('utf-8')),
                        'compressed_size': None,
                        'compression_ratio': None,
                        'quality': None,
                        'compression_type': None
                    },
                    'upload_info': {
                        'uploaded_at': timezone.now().isoformat(),
                        'data_type': 'xlsx_json'
                    }
                }
            
            self.save(update_fields=['xlsx_data', 'updated_at'])
            return self.xlsx_data
            
        except Exception as e:
            raise ValueError(f"Failed to process XLSX data: {str(e)}")
    
    def get_xlsx_data(self, decompress=True):
        """
        Retrieve XLSX data with optional decompression
        
        Args:
            decompress (bool): Whether to decompress the data if it's compressed
        
        Returns:
            dict: The XLSX data
        """
        if not self.xlsx_data:
            return None
        
        try:
            if decompress and self.xlsx_data.get('compressed_data'):
                import base64
                import json
                import gzip
                
                # Decode compressed base64 data
                compressed_data = base64.b64decode(self.xlsx_data['compressed_data'])
                
                # Decompress
                json_bytes = gzip.decompress(compressed_data)
                
                # Parse JSON with better encoding handling
                try:
                    return json.loads(json_bytes.decode('utf-8'))
                except UnicodeDecodeError:
                    # Try alternative encodings
                    for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                        try:
                            return json.loads(json_bytes.decode(encoding))
                        except UnicodeDecodeError:
                            continue
                    # If all fail, use error handling
                    return json.loads(json_bytes.decode('utf-8', errors='replace'))
            else:
                # If no compressed data, return original data (for backward compatibility)
                return self.xlsx_data.get('original_data')
                
        except Exception as e:
            raise ValueError(f"Failed to retrieve XLSX data: {str(e)}")
    
    def get_compression_info(self):
        """
        Get compression information for XLSX data
        
        Returns:
            dict: Compression information or None
        """
        return self.xlsx_data.get('compression_info') if self.xlsx_data else None
    
    def clear_xlsx_data(self):
        """Clear XLSX data from the campaign"""
        self.xlsx_data = None
        self.save(update_fields=['xlsx_data', 'updated_at'])
    
    def update_xlsx_data(self, base64_data, compress=True, quality=85):
        """
        Update existing XLSX data with new base64 string and compression
        
        Args:
            base64_data (str): New base64 encoded XLSX file data or JSON data
            compress (bool): Whether to compress the data
            quality (int): Compression quality (1-100)
        
        Returns:
            dict: Updated and stored data
        """
        import base64
        import json
        import gzip
        import io
        import pandas as pd
        
        try:
            # Validate input
            if not base64_data or not isinstance(base64_data, str):
                raise ValueError("Invalid base64_data: must be a non-empty string")
            
            # Clean the base64 data
            base64_data = base64_data.strip()
            
            # Handle different data URL formats
            if base64_data.startswith('data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,'):
                base64_data = base64_data.split(',')[1]
            elif base64_data.startswith('data:application/json;base64,'):
                base64_data = base64_data.split(',')[1]
            
            # Validate base64 format
            try:
                decoded_bytes = base64.b64decode(base64_data)
            except Exception as e:
                raise ValueError(f"Invalid base64 format: {str(e)}")
            
            # Check if decoded data is empty
            if not decoded_bytes:
                raise ValueError("Decoded base64 data is empty")
            
            # Try to read as XLSX file first
            try:
                # Read XLSX file using pandas
                xlsx_file = io.BytesIO(decoded_bytes)
                df = pd.read_excel(xlsx_file, engine='openpyxl')
                
                # Convert DataFrame to JSON-serializable format
                data = {
                    'sheets': {},
                    'metadata': {
                        'total_rows': len(df),
                        'total_columns': len(df.columns),
                        'columns': df.columns.tolist(),
                        'file_type': 'xlsx'
                    }
                }
                
                # Convert DataFrame to records (list of dictionaries)
                data['sheets']['Sheet1'] = df.to_dict('records')
                
            except Exception as xlsx_error:
                # If XLSX reading fails, try to decode as JSON
                try:
                    # Try different encodings with better error handling
                    encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
                    json_string = None
                    used_encoding = None
                    
                    for encoding in encodings_to_try:
                        try:
                            json_string = decoded_bytes.decode(encoding)
                            used_encoding = encoding
                            break
                        except UnicodeDecodeError:
                            continue
                    
                    if json_string is None:
                        # If all encodings fail, try to decode with error handling
                        try:
                            json_string = decoded_bytes.decode('utf-8', errors='replace')
                            used_encoding = 'utf-8 (with error replacement)'
                        except Exception as e:
                            raise ValueError(f"Unable to decode base64 data with any supported encoding. Error: {str(e)}")
                    
                    # Validate JSON format
                    try:
                        data = json.loads(json_string)
                    except json.JSONDecodeError as e:
                        raise ValueError(f"Invalid JSON format: {str(e)}. Used encoding: {used_encoding}")
                        
                except Exception as json_error:
                    raise ValueError(f"Failed to process data as XLSX file: {str(xlsx_error)}. Also failed to process as JSON: {str(json_error)}")
            
            # Get existing compression info for comparison
            old_compression_info = self.xlsx_data.get('compression_info') if self.xlsx_data else None
            
            # Compress if requested
            if compress:
                # Convert to JSON string for compression
                json_bytes = json.dumps(data, separators=(',', ':')).encode('utf-8')
                
                # Use gzip compression
                compressed_data = gzip.compress(json_bytes, compresslevel=min(9, max(1, quality // 10)))
                
                # Store compressed data as base64
                compressed_base64 = base64.b64encode(compressed_data).decode('utf-8')
                
                # Update with new data
                self.xlsx_data = {
                    'compressed_data': compressed_base64,
                    'compression_info': {
                        'compressed': True,
                        'original_size': len(json_bytes),
                        'compressed_size': len(compressed_data),
                        'compression_ratio': round(len(compressed_data) / len(json_bytes) * 100, 2),
                        'quality': quality,
                        'compression_type': 'gzip'
                    },
                    'upload_info': {
                        'uploaded_at': timezone.now().isoformat(),
                        'updated_at': timezone.now().isoformat(),
                        'data_type': 'xlsx_json',
                        'is_update': True
                    },
                    'update_history': {
                        'previous_compression_info': old_compression_info,
                        'update_count': (self.xlsx_data.get('update_history', {}).get('update_count', 0) + 1) if self.xlsx_data else 1
                    }
                }
            else:
                # Store uncompressed data
                self.xlsx_data = {
                    'original_data': data,
                    'compression_info': {
                        'compressed': False,
                        'original_size': len(json.dumps(data, separators=(',', ':')).encode('utf-8')),
                        'compressed_size': None,
                        'compression_ratio': None,
                        'quality': None,
                        'compression_type': None
                    },
                    'upload_info': {
                        'uploaded_at': timezone.now().isoformat(),
                        'updated_at': timezone.now().isoformat(),
                        'data_type': 'xlsx_json',
                        'is_update': True
                    },
                    'update_history': {
                        'previous_compression_info': old_compression_info,
                        'update_count': (self.xlsx_data.get('update_history', {}).get('update_count', 0) + 1) if self.xlsx_data else 1
                    }
                }
            
            self.save(update_fields=['xlsx_data', 'updated_at'])
            return self.xlsx_data
            
        except Exception as e:
            raise ValueError(f"Failed to update XLSX data: {str(e)}") 