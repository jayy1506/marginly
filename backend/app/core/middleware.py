from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SecurityHeadersMiddleware:
    """
    Pure ASGI middleware that injects OWASP security headers into all HTTP responses
    without buffering request bodies or interfering with multipart uploads.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Frame-Options"] = "DENY"
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-XSS-Protection"] = "1; mode=block"
                headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; "
                    "img-src 'self' data: https: blob:; "
                    "style-src 'self' 'unsafe-inline' https:; "
                    "script-src 'self' 'unsafe-inline' https:; "
                    "connect-src 'self' https: http: ws:; "
                    "font-src 'self' https: data:; "
                    "frame-ancestors 'none';"
                )
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
                headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

                if path.startswith("/api/"):
                    headers.setdefault("Cache-Control", "no-store, no-cache, must-revalidate, private")
                    headers.setdefault("Pragma", "no-cache")

            await send(message)

        await self.app(scope, receive, send_wrapper)
