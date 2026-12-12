from rest_framework.throttling import AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    """
    Strict rate limiting for authentication endpoints to prevent brute-force attacks.
    Applies the 'auth' throttle rate based on IP address.
    """

    scope = "auth"
