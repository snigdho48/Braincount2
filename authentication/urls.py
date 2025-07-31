from django.urls import path
from .api import MyTokenObtainPairView, LogoutAPIView

urlpatterns = [
    path('login/', MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('logout/', LogoutAPIView.as_view(), name='logout'),
] 