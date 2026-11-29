import os

def global_config(request):
    return {
        "API_BASE_URL": os.getenv("PUBLIC_GATEWAY_URL", "/api/v1"),
        "SITE_NAME": "TicketGo",
        "CURRENCY_SYMBOL": "UZS",
    }
