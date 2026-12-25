from django.urls import path
from django.db import connection, DatabaseError
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.response import Response


@api_view(["GET"])
@authentication_classes([])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return Response({"status": "unavailable"}, status=503)
    return Response({"status": "ok", "database": "postgresql"})


urlpatterns = [path("api/v1/health/", health)]
