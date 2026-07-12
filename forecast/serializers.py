from rest_framework import serializers

class ForecastSerializer(serializers.Serializer):
    """
    Serializes the forecast data into a JSON-compatible format.
    
    This is a standard Serializer, not a ModelSerializer, because the data
    is generated dynamically in the view rather than coming directly from
    a database model.
    """
    o3_forecast = serializers.FloatField(
        help_text="Forecasted Ozone (O₃) value in µg/m³."
    )
    no2_forecast = serializers.FloatField(
        help_text="Forecasted Nitrogen Dioxide (NO₂) value in µg/m³."
    )
    o3_level = serializers.CharField(
        max_length=50, 
        help_text="Categorical level for O₃ (e.g., 'Good', 'Moderate')."
    )
    no2_level = serializers.CharField(
        max_length=50, 
        help_text="Categorical level for NO₂ (e.g., 'Good', 'Moderate')."
    )
    location = serializers.CharField(
        max_length=255, 
        help_text="The user-provided location for the forecast."
    )
    error = serializers.CharField(
        max_length=255, 
        required=False, 
        allow_blank=True,
        help_text="Contains an error message if the forecast failed."
    )

