from django.db import DatabaseError, connection
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.routers import SimpleRouter

from market import accounts, catalog, ingestion, dashboard


@extend_schema(responses={200: dict, 503: dict})
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return Response({"status": "unavailable"}, status=503)
    return Response({"status": "ok", "database": "postgresql"})


router = SimpleRouter()
router.register("bonds", catalog.Bonds)
router.register("data/sources", catalog.Sources)
api = [
    path("health/", health),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("ingestion/status/", ingestion.Status.as_view()),
    *[
        path(f"ingestion/{kind}/", ingestion.Import.as_view(kind=kind))
        for kind in ("bonds", "trades", "gsec")
    ],
    *[
        path(f"auth/{view.__name__.lower()}/", view.as_view())
        for view in (
            accounts.CSRF,
            accounts.Register,
            accounts.Login,
            accounts.Refresh,
            accounts.Logout,
            accounts.Me,
        )
    ],
    *[
        path(f"dashboard/{kind}/", dashboard.Dashboard.as_view(kind=kind))
        for kind in (
            "overview",
            "yield-curve",
            "spread-trends",
            "rating-distribution",
            "maturity-distribution",
        )
    ],
    *router.urls,
]
urlpatterns = [path("api/v1/", include(api))]
