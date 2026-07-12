from django.urls import path
from forecast.api_views import ForecastAPIView
from users.api_views import SignUpAPIView  # Ensure this import is correct and the module exists
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    # --- Authentication Endpoints ---
    # The mobile app will POST to this to get a new user account.
    path('signup/', SignUpAPIView.as_view(), name='api_signup'),
    
    # The mobile app will POST username/password here to get access and refresh tokens.
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    
    # The mobile app can POST a refresh token here to get a new access token.
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # --- App-Specific Endpoints ---
    # The mobile app will make an authenticated GET request to this endpoint
    # to retrieve the pollution forecast.
    path('forecast/', ForecastAPIView.as_view(), name='api_forecast'),
]

