from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.auth.models import Group
from drf_spectacular.utils import extend_schema, OpenApiParameter

from authentication.models import CustomUser, Client, Stuff
from authentication.serializers_all.auth import UserSerializer, ClientSerializer, StuffSerializer
from shared.pagination import CustomPageNumberPagination


@extend_schema(
    tags=['User Management'],
    summary="User Management",
    description="""
    **User Management API**
    
    This API provides user administration and management operations.
    
    **Features:**
    - User CRUD operations (admin only)
    - Current user profile management
    - User statistics and analytics
    
    **Supported Operations:**
    - `GET /api/auth/users/` - List all users (admin only)
    - `GET /api/auth/users/{id}/` - Get user details (admin only)
    - `POST /api/auth/users/` - Create new user (admin only)
    - `PUT /api/auth/users/{id}/` - Update user (admin only)
    - `DELETE /api/auth/users/{id}/` - Delete user (admin only)
    - `GET /api/auth/users/me/` - Get current user profile
    - `PUT /api/auth/users/update_me/` - Update current user profile
    """
)
class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for User management operations
    """
    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]  # Only admins can manage users
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active', 'is_staff', 'is_superuser']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['username', 'email', 'date_joined', 'last_login']
    ordering = ['-date_joined']

    @extend_schema(
        summary="Get current user profile",
        description="Get the profile of the currently authenticated user"
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """Get current user profile"""
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    @extend_schema(
        summary="Update current user profile",
        description="Update the profile of the currently authenticated user"
    )
    @action(detail=False, methods=['put', 'patch'], permission_classes=[IsAuthenticated])
    def update_me(self, request):
        """Update current user profile"""
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


@extend_schema(
    tags=['User Management'],
    summary="Client Management",
    description="""
    **Client Management API**
    
    This API provides client account management operations.
    
    **Features:**
    - Client CRUD operations
    - Client registration
    - Client statistics
    
    **Supported Operations:**
    - `GET /api/auth/clients/` - List clients
    - `GET /api/auth/clients/{id}/` - Get client details
    - `POST /api/auth/clients/` - Create new client
    - `PUT /api/auth/clients/{id}/` - Update client
    - `DELETE /api/auth/clients/{id}/` - Delete client
    - `POST /api/auth/clients/register/` - Register new client
    - `GET /api/auth/clients/stats/` - Get client statistics (admin only)
    """
)
class ClientViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Client management operations
    """
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__username', 'user__email', 'address', 'phone_number']
    ordering_fields = ['user__username', 'user__date_joined']
    ordering = ['-user__date_joined']

    def get_queryset(self):
        """Filter queryset based on user permissions"""
        user = self.request.user
        
        # Check if user is authenticated
        if not user.is_authenticated:
            return Client.objects.none()
        
        # Admin users can see all clients
        if user.is_superuser or user.is_staff or user.groups.filter(name='admin').exists():
            return Client.objects.select_related('user')
        else:
            # Regular users can only see their own client profile
            return Client.objects.filter(user=user).select_related('user')

    @extend_schema(
        summary="Register new client",
        description="Register a new client account"
    )
    @action(detail=False, methods=['post'], permission_classes=[])
    def register(self, request):
        """Register a new client"""
        serializer = ClientSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Get client statistics",
        description="Get statistics about clients"
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def stats(self, request):
        """Get client statistics"""
        total_clients = Client.objects.count()
        active_clients = Client.objects.filter(user__is_active=True).count()
        inactive_clients = Client.objects.filter(user__is_active=False).count()
        
        return Response({
            'total_clients': total_clients,
            'active_clients': active_clients,
            'inactive_clients': inactive_clients,
        })


@extend_schema(
    tags=['User Management'],
    summary="Staff Management",
    description="""
    **Staff Management API**
    
    This API provides staff account management operations.
    
    **Features:**
    - Staff CRUD operations
    - Staff registration
    - Staff statistics
    
    **Supported Operations:**
    - `GET /api/auth/stuff/` - List staff
    - `GET /api/auth/stuff/{id}/` - Get staff details
    - `POST /api/auth/stuff/` - Create new staff
    - `PUT /api/auth/stuff/{id}/` - Update staff
    - `DELETE /api/auth/stuff/{id}/` - Delete staff
    - `POST /api/auth/stuff/register/` - Register new staff
    - `GET /api/auth/stuff/stats/` - Get staff statistics (admin only)
    """
)
class StuffViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Stuff management operations
    """
    queryset = Stuff.objects.all()
    serializer_class = StuffSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPageNumberPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__username', 'user__email', 'address', 'phone_number']
    ordering_fields = ['user__username', 'user__date_joined']
    ordering = ['-user__date_joined']

    def get_queryset(self):
        """Filter queryset based on user permissions"""
        user = self.request.user
        
        # Check if user is authenticated
        if not user.is_authenticated:
            return Stuff.objects.none()
        
        # Admin users can see all staff
        if user.is_superuser or user.is_staff:
            return Stuff.objects.select_related('user')
        else:
            # Regular users can only see their own stuff profile
            return Stuff.objects.filter(user=user).select_related('user')

    @extend_schema(
        summary="Register new stuff",
        description="Register a new stuff account"
    )
    @action(detail=False, methods=['post'], permission_classes=[])
    def register(self, request):
        """Register a new stuff"""
        serializer = StuffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        stuff = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Get stuff statistics",
        description="Get statistics about stuff"
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def stats(self, request):
        """Get stuff statistics"""
        total_stuff = Stuff.objects.count()
        active_stuff = Stuff.objects.filter(user__is_active=True).count()
        inactive_stuff = Stuff.objects.filter(user__is_active=False).count()
        
        return Response({
            'total_stuff': total_stuff,
            'active_stuff': active_stuff,
            'inactive_stuff': inactive_stuff,
        }) 