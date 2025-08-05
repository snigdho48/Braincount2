"""
Constants and choices for the Billboard model
"""
CONDITION_CHOICES = [
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('damaged', 'Damaged'),
        ('maintenance', 'Under Maintenance'),
        ('inactive', 'Inactive'),
    ]
BILLBOARD_TYPE =[
    ('LED', 'LED'),
    ('DIGITAL', 'DIGITAL'),
        ('STATIC', 'STATIC'),

 
]

FACING_INFO_CHOICES = [
    (1,1),
    (2,2),
    (3,3),
    (4,4),
]


DEFAULT_FACING_INFO =1

# Monthly Visit Choices for Campaigns
MONTHLY_VISIT_CHOICES = [
    (1, '1'),
    (2, '2'),
    (3, '3'),
    (4, '4'),
]

# Location Types
LOCATION_TYPE_CHOICES = [
    ('highway', 'Highway'),
    ('urban', 'Urban'),
    ('suburban', 'Suburban'),
    ('rural', 'Rural'),
    ('commercial', 'Commercial'),
    ('residential', 'Residential'),
    ('industrial', 'Industrial'),
]

# Traffic Direction Choices
TRAFFIC_DIRECTION_CHOICES = [
    ('north', 'North'),
    ('south', 'South'),
    ('east', 'East'),
    ('west', 'West'),
    ('northeast', 'Northeast'),
    ('northwest', 'Northwest'),
    ('southeast', 'Southeast'),
    ('southwest', 'Southwest'),
    ('bidirectional', 'Bidirectional'),
]

# Structure Type Choices
STRUCTURE_TYPE_CHOICES = [
    ('freestanding', 'Freestanding'),
    ('building_mounted', 'Building Mounted'),
    ('bridge_mounted', 'Bridge Mounted'),
    ('pole_mounted', 'Pole Mounted'),
    ('rooftop', 'Rooftop'),
    ('ground_mounted', 'Ground Mounted'),
]

# Billboard Validation Constants
MAX_PANEL_HEIGHT = 50  # meters
MAX_PANEL_WIDTH = 50   # meters
MAX_HEIGHT_FROM_GROUND = 100  # meters
MAX_BILLBOARD_IMAGES = 5

# Default Values
DEFAULT_LOCATION_TYPE = 'urban'
DEFAULT_TRAFFIC_DIRECTION = 'bidirectional'
DEFAULT_STRUCTURE_TYPE = 'freestanding'
DEFAULT_TOTAL_NEIGHBORS = 0 
DEFAULT_BILLBOARD_TYPE = 'STATIC'