import os
import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
def api_proxy_view(request, path=""):
    """
    Proxies all /api/* requests to the API Gateway (port 8000)
    allowing the frontend to work seamlessly whether accessed on port 80 or directly on port 3000.
    """
    gateway_url = os.getenv("API_GATEWAY_URL", "http://api_gateway:8000/api/v1").rstrip("/")
    clean_path = path.lstrip("/")
    if clean_path.startswith("v1/"):
        clean_path = clean_path[3:]
    elif clean_path == "v1":
        clean_path = ""

    if clean_path:
        upstream_url = f"{gateway_url}/{clean_path}"
    else:
        upstream_url = f"{gateway_url}/"

    if request.META.get("QUERY_STRING"):
        upstream_url = f"{upstream_url}?{request.META['QUERY_STRING']}"

    headers = {k: v for k, v in request.headers.items() if k.lower() not in ["host", "content-length"]}
    headers["Host"] = "localhost"

    try:
        response = requests.request(
            method=request.method,
            url=upstream_url,
            headers=headers,
            data=request.body,
            cookies=request.COOKIES,
            timeout=30,
        )
        excluded_headers = ["content-encoding", "content-length", "transfer-encoding", "connection"]
        response_headers = {k: v for k, v in response.headers.items() if k.lower() not in excluded_headers}
        return HttpResponse(content=response.content, status=response.status_code, headers=response_headers)
    except Exception as e:
        return JsonResponse({"error": f"Gateway unavailable: {str(e)}"}, status=503)


def home_view(request):
    return render(request, "index.html")


def login_view(request):
    return render(request, "login.html")


def register_view(request):
    return render(request, "register.html")


def events_view(request):
    return render(request, "events.html")


def event_detail_view(request, event_id):
    return render(request, "event_detail.html", {"event_id": event_id})


def seat_selection_view(request, event_id):
    return render(request, "seat_selection.html", {"event_id": event_id})


def booking_confirm_view(request, booking_id):
    return render(request, "booking_confirm.html", {"booking_id": booking_id})


def payment_view(request, booking_id):
    return render(request, "payment.html", {"booking_id": booking_id})


def my_tickets_view(request):
    return render(request, "my_tickets.html")


def ticket_detail_view(request, ticket_id):
    return render(request, "ticket_detail.html", {"ticket_id": ticket_id})


def profile_view(request):
    return render(request, "profile.html")


def organizer_dashboard_view(request):
    return render(request, "organizer_dashboard.html")


def admin_dashboard_view(request):
    return render(request, "admin_dashboard.html")
