from django.db import connection
from django.http import JsonResponse


def health(request):
    with connection.cursor() as c:
        c.execute("SELECT 1")
    return JsonResponse({"ready": True})
