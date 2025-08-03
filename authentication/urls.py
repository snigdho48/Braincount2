from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api import MyTokenObtainPairView, LogoutAPIView, UserViewSet, ClientViewSet, StuffViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'clients', ClientViewSet)
router.register(r'stuff', StuffViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('login/', MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('logout/', LogoutAPIView.as_view(), name='logout'),
] 