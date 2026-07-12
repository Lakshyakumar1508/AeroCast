from rest_framework import generics, permissions
from .serializers import UserRegistrationSerializer
from django.contrib.auth import get_user_model

User = get_user_model()

class SignUpAPIView(generics.CreateAPIView):
    """
    API endpoint for user registration.
    
    This view handles POST requests to create a new user. It uses the
    UserRegistrationSerializer to validate the incoming data (username,
    email, location, and passwords).
    """
    queryset = User.objects.all()
    # By setting permission_classes to AllowAny, we let any user,
    # whether authenticated or not, access this endpoint to create an account.
    permission_classes = (permissions.AllowAny,) 
    serializer_class = UserRegistrationSerializer
