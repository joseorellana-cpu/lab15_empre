"""Serializers of the identity: the user the client shows and the JWT pair answered at login."""
from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "username", "first_name", "last_name", "email", "is_staff"]
        read_only_fields = fields


class LoginSerializer(TokenObtainPairSerializer):
    """Validates against Django's authentication (simplejwt) and adds the identity to {access, refresh}."""

    default_error_messages = {"no_active_account": "Usuario o contraseña incorrectos."}

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data
