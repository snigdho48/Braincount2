from django.urls import path, include
from rest_framework.routers import DefaultRouter
from monitoring.api import BillboardViewSet, CampaignViewSet

# Create router and register viewsets
router = DefaultRouter()
router.register(r'billboards', BillboardViewSet)
router.register(r'campaigns', CampaignViewSet)

urlpatterns = [
    path('', include(router.urls)),
] 