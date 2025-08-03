from django.urls import path, include
from rest_framework.routers import DefaultRouter
from measurement.api import BillboardViewSet, CampaignViewSet, ReportAPIView, DashboardAPIView

router = DefaultRouter()
router.register(r'billboards', BillboardViewSet)
router.register(r'campaigns', CampaignViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('reports/', ReportAPIView.as_view(), name='reports'),
    path('dashboard/', DashboardAPIView.as_view(), name='dashboard'),
] 