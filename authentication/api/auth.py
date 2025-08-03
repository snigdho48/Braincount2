from rest_framework_simplejwt.views import TokenObtainPairView
from authentication.serializers_all import MyTokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiExample
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
# Custom token view that extends the default JWT token view
# Adds additional user information to the token payload
@extend_schema(
    tags=['Authentication'],
    summary="Login",
    description="Authenticate user and get JWT tokens",
    examples=[
        OpenApiExample(
            'Login Request',
            value={
                "username": "advertiser1",
                "password": "password123"
            },
            request_only=True,
            description="Login with username and password"
        ),
        OpenApiExample(
            'Login Response',
            value={
                "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoxNzM1NzI4MDAwLCJpYXQiOjE3MzU3MjgwMDAsImp0aSI6IjEyMzQ1Njc4OTAiLCJ1c2VyX2lkIjoxLCJ1c2VybmFtZSI6ImFkdmVydGlzZXIxIiwiZW1haWwiOiJhZHZlcnRpc2VyQGV4YW1wbGUuY29tIiwidXNlcl9ncm91cHMiOlsiQWR2ZXJ0aXNlciJdfQ.abcdefghijklmnopqrstuvwxyz",
                "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTczNTcyODAwMCwiaWF0IjoxNzM1NzI4MDAwLCJqdGkiOiIxMjM0NTY3ODkwIiwidXNlcl9pZCI6MSwidXNlcm5hbWUiOiJhZHZlcnRpc2VyMSIsImVtYWlsIjoiYWR2ZXJ0aXNlckBleGFtcGxlLmNvbSIsInVzZXJfZ3JvdXBzIjpbIkFkdmVydGlzZXIiXX0.abcdefghijklmnopqrstuvwxyz",
                "username": "advertiser1",
                "email": "advertiser@example.com",
                "user_group": "Advertiser"
            },
            response_only=True,
            status_codes=['200']
        )
    ],
    responses={
        200: {
            "type": "object",
            "properties": {
                "token": {"type": "string", "description": "JWT access token"},
                "refresh": {"type": "string", "description": "JWT refresh token"},
                "username": {"type": "string", "description": "User username"},
                "email": {"type": "string", "description": "User email"},
                "user_group": {"type": "string", "description": "User's primary group"}
            }
        },
        400: {
            "type": "object",
            "properties": {
                "detail": {"type": "string", "description": "Authentication error message"}
            }
        }
    }
)
class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer


# Handles user logout by blacklisting the refresh token
# This ensures the token cannot be used again after logout
class LogoutAPIView(APIView):
    @extend_schema(
            tags=['Authentication'],

        summary="Logout",
        description="Logout user by blacklisting the refresh token",
        examples=[
            OpenApiExample(
                'Logout Request',
                value={
                    "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTczNTcyODAwMCwiaWF0IjoxNzM1NzI4MDAwLCJqdGkiOiIxMjM0NTY3ODkwIiwidXNlcl9pZCI6MSwidXNlcm5hbWUiOiJhZHZlcnRpc2VyMSIsImVtYWlsIjoiYWR2ZXJ0aXNlckBleGFtcGxlLmNvbSIsInVzZXJfZ3JvdXBzIjpbIkFkdmVydGlzZXIiXX0.abcdefghijklmnopqrstuvwxyz"
                },
                request_only=True,
                description="Include refresh token in Authorization header"
            ),
            OpenApiExample(
                'Logout Success Response',
                value={
                    "message": "Logout successful"
                },
                response_only=True,
                status_codes=['200']
            ),
            OpenApiExample(
                'Logout Error Response',
                value={
                    "message": "Invalid token"
                },
                response_only=True,
                status_codes=['400']
            )
        ],
        responses={
            200: {"type": "object", "properties": {"message": {"type": "string"}}},
            400: {"type": "object", "properties": {"message": {"type": "string"}}}
        }
    )
    def get(self, request, format=None):
        try:
            # Get the refresh token from the Authorization header
            refresh_token = request.headers.get('Authorization')
            if not refresh_token:
                return Response(
                    {"message": "Refresh token not found"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Extract the token from the "Bearer <token>" format
            token = RefreshToken(refresh_token.split(' ')[1])
            # Add the token to the blacklist
            token.blacklist()
            return Response(
                {"message": "Logout successful"}, 
                status=status.HTTP_200_OK
            )
        except (TokenError, InvalidToken) as e:
            # Handle invalid or expired tokens
            return Response(
                {"message": "Invalid token"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            # Handle any other unexpected errors
            return Response(
                {"message": str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )