"""Serve the Vite/React SPA built into templates/frontend + static/frontend."""

from pathlib import Path

from django.conf import settings
from django.http import HttpResponse


def spa_index(request):
    """
    Return the built index.html for client-side routes.

    Uses raw HTML (not Django template rendering) so Vite markup with
    curly braces cannot be mis-parsed as Django template tags.
    """
    index_path = Path(settings.BASE_DIR) / "templates" / "frontend" / "index.html"
    if not index_path.is_file():
        return HttpResponse(
            (
                "<!DOCTYPE html><html><body style='font-family:sans-serif;padding:2rem'>"
                "<h1>Frontend not built</h1>"
                "<p>From the project root run:</p>"
                "<pre style='background:#f4f4f4;padding:1rem'>cd frontend && npm run build</pre>"
                "<p>That copies the app into <code>static/frontend</code> and "
                "<code>templates/frontend</code>.</p>"
                "</body></html>"
            ),
            status=503,
            content_type="text/html; charset=utf-8",
        )

    return HttpResponse(
        index_path.read_text(encoding="utf-8"),
        content_type="text/html; charset=utf-8",
    )
