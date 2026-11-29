import logging
import os
import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

logger = logging.getLogger("gateway.proxy")


class BaseProxyView(APIView):
    """
    High-performance Reverse Proxy forwarding client requests to target microservice.
    Inspects JWT authentication, extracts user claims and injects security headers.
    """
    target_service_url = ""

    def dispatch(self, request, *args, **kwargs):
        path = kwargs.get("path", "")
        # Construct upstream URL
        upstream_url = f"{self.target_service_url}/{path}"
        if request.META.get("QUERY_STRING"):
            upstream_url = f"{upstream_url}?{request.META['QUERY_STRING']}"

        # Prepare request headers to forward
        headers = {}
        for key, value in request.headers.items():
            if key.lower() not in ["host", "content-length"]:
                headers[key] = value
        headers["Host"] = "localhost"

        # JWT Token Inspection & Header Enrichment
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token_str = auth_header.split(" ")[1]
            try:
                token = AccessToken(token_str)
                headers["X-User-Id"] = str(token.get("user_id", ""))
                headers["X-User-Role"] = str(token.get("role", ""))
                headers["X-User-Email"] = str(token.get("email", ""))
            except Exception:
                pass

        try:
            response = requests.request(
                method=request.method,
                url=upstream_url,
                headers=headers,
                data=request.body,
                cookies=request.COOKIES,
                timeout=30,
            )

            # Build Django response
            excluded_headers = [
                "content-encoding",
                "content-length",
                "transfer-encoding",
                "connection",
            ]
            response_headers = {
                name: val
                for name, val in response.headers.items()
                if name.lower() not in excluded_headers
            }

            return HttpResponse(
                content=response.content,
                status=response.status_code,
                headers=response_headers,
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Gateway failed forwarding to {upstream_url}: {e}")
            return JsonResponse(
                {
                    "error": "Upstream microservice unavailable.",
                    "target_service": self.target_service_url,
                    "details": str(e),
                },
                status=503,
            )


class UserProxyView(BaseProxyView):
    target_service_url = os.getenv("USER_SERVICE_URL", "http://user_service:8001")


class EventProxyView(BaseProxyView):
    target_service_url = os.getenv("EVENT_SERVICE_URL", "http://event_service:8002")


class BookingProxyView(BaseProxyView):
    target_service_url = os.getenv("BOOKING_SERVICE_URL", "http://booking_service:8003")


class PaymentProxyView(BaseProxyView):
    target_service_url = os.getenv("PAYMENT_SERVICE_URL", "http://payment_service:8004")
