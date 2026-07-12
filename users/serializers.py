from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

# Get the active user model, which is your CustomUser model
User = get_user_model()

class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for handling user registration requests.
    
    This serializer validates the input data for creating a new user,
    ensuring that the provided passwords match and that all required
    fields are present. It also handles the secure creation of the
    user object with a hashed password.
    """
    # Add an extra field to confirm the password.
    # 'write_only=True' means this field will be used for validation
    # but will not be included in the API's output.
    password2 = serializers.CharField(style={'input_type': 'password'}, write_only=True)

    class Meta:
        model = User
        # Define the fields that the API will accept for registration.
        fields = ['username', 'email', 'location', 'password', 'password2']
        extra_kwargs = {
            # Ensure the password field is write-only for security so it's not sent back.
            'password': {'write_only': True}
        }

    def validate(self, data):
        """
        Custom validation to ensure that the two password fields match.
        This method is automatically called by DRF during validation.
        """
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Passwords must match."})
        return data

    def create(self, validated_data):
        """
        Create and return a new `CustomUser` instance, given the validated data.
        This method is called when .save() is called on the serializer.
        """
        # Remove the confirmation password from the data before creating the user,
        # as it's not part of the User model.
        validated_data.pop('password2')
        
        # Use Django's `create_user` manager method, which automatically
        # handles the hashing of the password for security.
        user = User.objects.create_user(**validated_data)
        return user