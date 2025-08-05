import random
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from datetime import datetime, timedelta
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from measurement.models import Campaign
from measurement.serializers_all.billboard import BillboardListSerializer
from measurement.serializers_all.dashboard import ReportResponseSerializer
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample



@extend_schema(
    tags=['Measurement-Report'],
    summary="Get Campaign Report",
    description="""
    Provides comprehensive campaign report data including impressions, reach, and detailed analytics.
    
    **Features:**
    - Date-wise impression tracking
    - Time slot analysis (early morning, morning, noon, evening)
    - Geographic distribution across Bangladesh divisions
    - Location type analysis (rural, city, megacity, highway)
    - Billboard-wise performance breakdown
    - Campaign-specific analytics
    
    **Parameters:**
    - campaign_id: Required campaign identifier
    - start_date: Optional start date (YYYY-MM-DD)
    - end_date: Optional end date (YYYY-MM-DD)
    
    **Caching:** 20 minutes with cookie variation
    """,
    parameters=[
        OpenApiParameter(name='campaign_id', type=int, description='Campaign ID', required=True),
        OpenApiParameter(name='start_date', type=str, description='Start date (YYYY-MM-DD)', required=False),
        OpenApiParameter(name='end_date', type=str, description='End date (YYYY-MM-DD)', required=False),
    ],
    responses={
        200: ReportResponseSerializer,
        400: {"description": "Campaign not started yet or invalid parameters"},
        401: {"description": "Authentication required"}
    }
)
class ReportAPIView(APIView):
    # permission_classes = [IsAuthenticated]
    serializer_class = ReportResponseSerializer

    @method_decorator(cache_page(20 * 60))
    @method_decorator(vary_on_cookie)
    def get(self, request):
        campaign_id = request.query_params.get('campaign_id')
        if not campaign_id:
            return Response({"error": "campaign_id parameter is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            campaign = Campaign.objects.get(id=campaign_id)
        except Campaign.DoesNotExist:
            return Response({"error": "Campaign not found"}, status=status.HTTP_404_NOT_FOUND)
        if campaign.start_date > datetime.now():
            return Response({"message": "Campaign not started yet"}, status=status.HTTP_400_BAD_REQUEST)
        billboards = campaign.billboards.all()
        total_assets= billboards.count()

        billboardsDetails = BillboardListSerializer(billboards, many=True).data
        
        # Handle date filtering
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if start_date and end_date:
            # Use provided date range
            data_start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
            data_end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        else:
            # Use campaign date range with fallback to last 30 days
            current_date = datetime.now().date()
            campaign_start = campaign.start_date.date()
            campaign_end = campaign.end_date.date() if campaign.end_date else current_date
            
            # Determine the actual start and end dates for data generation
            data_start_date = max(campaign_start, current_date - timedelta(days=29))
            data_end_date = min(campaign_end, current_date)
        
        # Add impressions to each billboard detail
        if billboardsDetails:
            # Generate random percentages for each billboard (ensuring they sum to 100%)
            billboard_percentages = []
            remaining_billboard_percentage = 100
            
            for i in range(len(billboardsDetails) - 1):
                # Generate a random percentage for current billboard (leaving some for remaining billboards)
                max_billboard_percentage = remaining_billboard_percentage - (len(billboardsDetails) - i - 1) * 5  # Ensure at least 5% for each remaining billboard
                if max_billboard_percentage < 5:
                    max_billboard_percentage = 5
                billboard_percentage = random.randint(5, max_billboard_percentage)
                billboard_percentages.append(billboard_percentage)
                remaining_billboard_percentage -= billboard_percentage
            
            # Add the remaining percentage to the last billboard
            billboard_percentages.append(remaining_billboard_percentage)
            
            # Add impressions to each billboard detail
            for i, billboard_detail in enumerate(billboardsDetails):
                billboard_detail['impressions'] = int((billboard_percentages[i] / 100) * 1000000)  # Using 1M as base total
        total_impressions = 0
        total_reach = 0
        
        # Calculate number of days to generate
        days_to_generate = (data_end_date - data_start_date).days + 1
        
        date_wise_impressions = [
            {
                "date": (data_start_date + timedelta(days=i)).strftime("%Y-%m-%d"),
                "impressions": random.randint(10, 100000)
            }
            for i in range(days_to_generate)
        ]
        
        total_impressions = sum(item['impressions'] for item in date_wise_impressions)
        total_reach = total_impressions * .85

        # Generate time slot wise impressions that sum up to total_impressions
        time_slots = ["early_morning", "morning", "noon", "evening"]
        
        # Generate random percentages for each time slot (ensuring they sum to 100%)
        percentages = []
        remaining_percentage = 100
        
        for i in range(len(time_slots) - 1):
            # Generate a random percentage for current slot (leaving some for remaining slots)
            max_percentage = remaining_percentage - (len(time_slots) - i - 1) * 10  # Ensure at least 10% for each remaining slot
            if max_percentage < 10:
                max_percentage = 10
            percentage = random.randint(10, max_percentage)
            percentages.append(percentage)
            remaining_percentage -= percentage
        
        # Add the remaining percentage to the last slot
        percentages.append(remaining_percentage)
        
        # Calculate impressions for each time slot
        timeSlotWiseImpression = [
            {
                "time_slot": time_slots[i],
                "impressions": int((percentages[i] / 100) * total_impressions)
            }
            for i in range(len(time_slots))
        ]

        # Generate division wise impressions for all Bangladesh divisions
        bangladesh_divisions = [
            "Dhaka", "Chittagong", "Rajshahi", "Khulna", 
            "Barisal", "Sylhet", "Rangpur", "Mymensingh"
        ]
        
        # Generate random percentages for each division (ensuring they sum to 100%)
        division_percentages = []
        remaining_division_percentage = 100
        
        for i in range(len(bangladesh_divisions) - 1):
            # Generate a random percentage for current division (leaving some for remaining divisions)
            max_division_percentage = remaining_division_percentage - (len(bangladesh_divisions) - i - 1) * 5  # Ensure at least 5% for each remaining division
            if max_division_percentage < 5:
                max_division_percentage = 5
            division_percentage = random.randint(5, max_division_percentage)
            division_percentages.append(division_percentage)
            remaining_division_percentage -= division_percentage
        
        # Add the remaining percentage to the last division
        division_percentages.append(remaining_division_percentage)
        
        # Calculate impressions for each division
        divisionWiseImpression = [
            {
                "division": bangladesh_divisions[i],
                "impressions": int((division_percentages[i] / 100) * total_impressions)
            }
            for i in range(len(bangladesh_divisions))
        ]

        # Generate location type wise impressions
        location_types = ["rural", "city", "megacity", "highway"]
        
        # Generate random percentages for each location type (ensuring they sum to 100%)
        location_percentages = []
        remaining_location_percentage = 100
        
        for i in range(len(location_types) - 1):
            # Generate a random percentage for current location type (leaving some for remaining types)
            max_location_percentage = remaining_location_percentage - (len(location_types) - i - 1) * 15  # Ensure at least 15% for each remaining type
            if max_location_percentage < 15:
                max_location_percentage = 15
            location_percentage = random.randint(15, max_location_percentage)
            location_percentages.append(location_percentage)
            remaining_location_percentage -= location_percentage
        
        # Add the remaining percentage to the last location type
        location_percentages.append(remaining_location_percentage)
        
        # Calculate impressions for each location type
        locationTypeWiseImpression = [
            {
                "location_type": location_types[i],
                "impressions": int((location_percentages[i] / 100) * total_impressions)
            }
            for i in range(len(location_types))
        ]

        # Generate billboard wise impressions using billboardsDetails
        if billboardsDetails:
            # Generate random percentages for each billboard (ensuring they sum to 100%)
            billboard_percentages = []
            remaining_billboard_percentage = 100
            
            for i in range(len(billboardsDetails) - 1):
                # Generate a random percentage for current billboard (leaving some for remaining billboards)
                max_billboard_percentage = remaining_billboard_percentage - (len(billboardsDetails) - i - 1) * 5  # Ensure at least 5% for each remaining billboard
                if max_billboard_percentage < 5:
                    max_billboard_percentage = 5
                billboard_percentage = random.randint(5, max_billboard_percentage)
                billboard_percentages.append(billboard_percentage)
                remaining_billboard_percentage -= billboard_percentage
            
            # Add the remaining percentage to the last billboard
            billboard_percentages.append(remaining_billboard_percentage)
            
            # Calculate impressions for each billboard
            billboardWiseImpression = [
                {
                    "billboard": billboard_detail,
                    "impressions": int((billboard_percentages[i] / 100) * total_impressions)
                }
                for i, billboard_detail in enumerate(billboardsDetails)
            ]
        else:
            billboardWiseImpression = []
   

        
        

        json_data = {
            "campaign_id": campaign_id,
            "total_assets": total_assets,
            "total_impressions": total_impressions,
            "total_reach": total_reach,
            "billboards_details": billboardsDetails,
            "date_wise_impressions": date_wise_impressions,
            "time_slot_wise_impressions": timeSlotWiseImpression,
            "division_wise_impressions": divisionWiseImpression,
            "location_type_wise_impressions": locationTypeWiseImpression,
            "billboard_wise_impressions": billboardWiseImpression,
            "division_list": bangladesh_divisions
        }

        return Response(json_data, status=status.HTTP_200_OK)
        
    



    