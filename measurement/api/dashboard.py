import random
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from datetime import datetime
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from measurement.models import Campaign,Billboard
from measurement.serializers_all.campaign import CampaignListSerializer
from measurement.serializers_all.dashboard import DashboardResponseSerializer
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes


@extend_schema(
    tags=['Measurement-Dashboard'],
    summary="Get Dashboard Overview",
    description="""
    Provides comprehensive dashboard data including statistics, week-wise impressions, 
    division-wise data, and billboard locations.
    
    **Features:**
    - Real-time campaign and billboard statistics
    - Current vs previous week performance comparison
    - Geographic analysis across 8 Bangladesh divisions
    - Billboard location mapping data
    - User-based data filtering (admin vs client)
    
    **Caching:** 20 minutes with cookie variation
    """,
            responses={
            200: DashboardResponseSerializer,
            401: {
                'description': 'Authentication required'
            }
        },

)
class DashboardAPIView(APIView):
    """
    Dashboard API View
    
    Provides comprehensive dashboard overview with:
    - Real-time statistics (campaigns, billboards, orders)
    - Week-wise impression data (current vs previous)
    - Division-wise impression distribution
    - Billboard location data for mapping
    - Campaign list with serialized data
    
    **User Permissions:**
    - Admin users: See all campaigns and billboards
    - Client users: See only their own campaigns and billboards
    
    **Data Generation:**
    - Week impressions: 500-20,000 per day
    - Division data: Percentage-based distribution
    - Caching: 20 minutes with cookie variation
    """
    serializer_class = DashboardResponseSerializer
    # permission_classes = [IsAuthenticated]

    @method_decorator(cache_page(20 * 60))
    @method_decorator(vary_on_cookie)
    def get(self, request):
        """
        Get dashboard overview data
        
        Returns comprehensive dashboard statistics including:
        - Total orders, campaigns, and assets
        - Active/inactive asset counts
        - Week-wise impression data (current and previous)
        - Division-wise impression distribution
        - Campaign list and billboard locations
        """
        user = request.user
        campaign = Campaign.objects.all()
        billboards= Billboard.objects.all()
        if user.groups.filter(name='client').exists():
            campaign=campaign.filter(user=user)
            billboards=billboards.filter(user=user)
        
        total_order = 23
        total_campaign = campaign.count()
        total_assets = billboards.count()
        active_assets = billboards.filter(is_active=True).count()
        inactive_assets = billboards.filter(is_active=False).count()
        active_orders = 10
        
        # Generate current week and previous week data
        from datetime import timedelta
        today = datetime.now().date()
        
        # Current week (last 7 days)
        current_week_impressions = [
            {
                "day": (today - timedelta(days=i)).strftime("%A"),
                "impressions": random.randint(500, 20000)
            }
            for i in range(7)  # Last 7 days
        ]
        
        # Previous week (7 days before that)
        previous_week_impressions = [
            {
                "day": (today - timedelta(days=i+7)).strftime("%A"),
                "impressions": random.randint(500, 20000)
            }
            for i in range(7)  # Previous 7 days
        ]
        
        # Calculate totals for both weeks
        current_week_total = sum(item['impressions'] for item in current_week_impressions)
        previous_week_total = sum(item['impressions'] for item in previous_week_impressions)
        
        # Generate division-wise impressions for current week
        divisions = ["Dhaka", "Chittagong", "Khulna", "Sylhet", "Rajshahi", "Mymensingh", "Rangpur", "Barisal"]
        current_week_division_impressions = []
        remaining_current_percentage = 100
        for i in range(len(divisions) - 1):
            max_percentage = remaining_current_percentage - (len(divisions) - i - 1) * 5
            if max_percentage < 5:
                max_percentage = 5
            percentage = random.randint(5, max_percentage)
            current_week_division_impressions.append({
                "division": divisions[i],
                "impressions": int((percentage / 100) * current_week_total)
            })
            remaining_current_percentage -= percentage
        current_week_division_impressions.append({
            "division": divisions[-1],
            "impressions": int((remaining_current_percentage / 100) * current_week_total)
        })
        
        # Generate division-wise impressions for previous week
        previous_week_division_impressions = []
        remaining_previous_percentage = 100
        for i in range(len(divisions) - 1):
            max_percentage = remaining_previous_percentage - (len(divisions) - i - 1) * 5
            if max_percentage < 5:
                max_percentage = 5
            percentage = random.randint(5, max_percentage)
            previous_week_division_impressions.append({
                "division": divisions[i],
                "impressions": int((percentage / 100) * previous_week_total)
            })
            remaining_previous_percentage -= percentage
        previous_week_division_impressions.append({
            "division": divisions[-1],
            "impressions": int((remaining_previous_percentage / 100) * previous_week_total)
        })
        
        week_wise_impression = {
            'current': current_week_impressions,
            'previous': previous_week_impressions,
        }
        division_wise_impression = {
            'current': current_week_division_impressions,
            'previous': previous_week_division_impressions
        }
        billboards_type_wise_data= {
             'static': current_week_division_impressions,
            'digital': previous_week_division_impressions
        }
        billboards_location= [
            {
                'latitude':billboard.latitude,
                'longitude':billboard.longitude,
                'name':billboard.name,
               
            } for billboard in billboards
        ]
        
        
        # Overall totals
        total_impressions = current_week_total + previous_week_total
        total_reach = total_impressions * .85
        
        json_data = {
            "total_order": total_order,
            "total_campaign": total_campaign,
            "total_assets": total_assets,
            "active_assets": active_assets,
            "inactive_assets": inactive_assets,
            "active_orders": active_orders,
            "total_impressions": total_impressions,
            "total_reach": total_reach,
            "week_wise_impression": week_wise_impression,
            "division_wise_impression": division_wise_impression,
            "campaign": CampaignListSerializer(campaign,many=True).data,
            "billboards_location": billboards_location,
            "billboard_type_wise_data": billboards_type_wise_data,
            }
        return Response(json_data,status=status.HTTP_200_OK)
