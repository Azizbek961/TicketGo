import json
import logging
import time
from django.conf import settings
from django.http import JsonResponse

logger = logging.getLogger("gateway.middleware")


class RateLimitingMiddleware:
    """
    Redis/In-memory sliding window rate limiter.
    Permits up to 120 requests per minute per client IP.
    """
    RATE_LIMIT = 120  # requests per minute
    WINDOW = 60       # seconds

    def __init__(self, get_response):
        self.get_response = get_response
        self._in_memory_cache = {}

    def __call__(self, request):
        client_ip = self.get_client_ip(request)
        if not self.is_allowed(client_ip):
            return JsonResponse(
                {
                    "error": "Rate limit exceeded. Please try again in a minute.",
                    "status_code": 429,
                    "retry_after": self.WINDOW,
                },
                status=429,
            )
        return self.get_response(request)

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "127.0.0.1")

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        # Clean up and check in-memory cache
        history = self._in_memory_cache.get(client_ip, [])
        history = [t for t in history if now - t < self.WINDOW]

        if len(history) >= self.RATE_LIMIT:
            return False

        history.append(now)
        self._in_memory_cache[client_ip] = history
        return True


class CentralizedErrorMiddleware:
    """
    Catches unhandled exceptions and formats standard JSON error response.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
            return response
        except Exception as e:
            logger.exception(f"Unhandled Gateway Error: {e}")
            return JsonResponse(
                {
                    "error": "Internal Gateway Error",
                    "details": str(e) if settings.DEBUG else "An unexpected error occurred.",
                    "status_code": 500,
                    "timestamp": time.time(),
                },
                status=500,
            )
