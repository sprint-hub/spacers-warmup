from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


def _database_is_healthy():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return False
    return True


@never_cache
@require_safe
def health(request):
    """Liveness/readiness probe for uptime monitors and hosting platforms."""
    database_ok = _database_is_healthy()
    status = "ok" if database_ok else "error"
    return JsonResponse(
        {"status": status, "database": status},
        status=200 if database_ok else 503,
    )
