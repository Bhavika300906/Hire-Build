from django.http import HttpResponse, JsonResponse
from django.urls import include, path

from api.urls import ROUTES


# Return a helpful JSON index at / instead of a 404 when opening the server in a browser.
def api_index(_request):
    return JsonResponse({
        "service": "HireBuild API",
        "status": "ok",
        "endpoints": [f"/api/{route}" for route, _ in ROUTES],
    })


urlpatterns = [
    path("", api_index),
    path("favicon.ico", lambda _r: HttpResponse(status=204)),
    path("api/", include("api.urls")),
]
