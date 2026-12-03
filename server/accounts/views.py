"""Login with JWT: POST /api/auth/token/ -> {access, refresh, user}; POST /api/auth/token/refresh/ -> {access}."""
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import LoginSerializer, UserSerializer


class LoginView(TokenObtainPairView):
    """Obtains the pair of tokens. Public: it is how a person gets a token."""

    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class RefreshView(TokenRefreshView):
    """Renews the access token with a valid refresh token. Public: the refresh token is the credential."""

    permission_classes = [AllowAny]


class MeView(APIView):
    """GET /api/auth/me/ -> the identity behind the access token (401 without a valid token)."""

    def get(self, request):
        return Response(UserSerializer(request.user).data)
