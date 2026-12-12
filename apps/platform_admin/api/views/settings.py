from dj_rest_auth.jwt_auth import JWTCookieAuthentication
from rest_framework import generics

from apps.access.permissions import IsSystemAdmin
from apps.core.models.system import PlatformSettings
from apps.platform_admin.api.serializers.settings import PlatformSettingsSerializer


class PlatformSettingsAPIView(generics.RetrieveUpdateAPIView):
    """
    Retrieve or update global platform settings.
    This is a singleton endpoint.
    """

    authentication_classes = [JWTCookieAuthentication]
    permission_classes = [IsSystemAdmin]
    serializer_class = PlatformSettingsSerializer

    def get_object(self):
        return PlatformSettings.get_settings()
