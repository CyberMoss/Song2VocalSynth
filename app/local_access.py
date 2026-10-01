"""Browser access restrictions for a single-user loopback service."""
from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class LocalAccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        host = request.headers.get("host", "")
        try:
            target = urlsplit("//" + host)
            valid_host = target.hostname in {"127.0.0.1", "localhost", "::1"}
            valid_host = valid_host and not target.username and not target.password and not target.path
            _ = target.port  # Reject invalid ports rather than forwarding the request.
        except ValueError:
            valid_host = False
        if not valid_host:
            return JSONResponse({"detail": "This service only accepts localhost requests."}, status_code=400)
        if request.url.path.startswith("/api/"):
            origin = request.headers.get("origin")
            if origin and origin not in {f"http://{host}", f"https://{host}"}:
                return JSONResponse({"detail": "Cross-origin API requests are not allowed."}, status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                return JSONResponse({"detail": "Cross-site API requests are not allowed."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response
