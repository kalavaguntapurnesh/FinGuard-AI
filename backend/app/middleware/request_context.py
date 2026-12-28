"""Bound request bodies, provide correlation IDs, and log only safe metadata."""

from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any, Awaitable, Callable


class RequestContextMiddleware:
    def __init__(self, app: Any, max_body_bytes: int, api_prefix: str, logger: logging.Logger):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.api_prefix = api_prefix
        self.logger = logger

    async def __call__(self, scope: dict[str, Any], receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        path = scope.get("path", "")
        method = scope.get("method", "")
        headers = {
            key.lower(): value
            for key, value in scope.get("headers", [])
        }
        start = time.perf_counter()
        status_code = 500

        async def respond(status: int, code: str, message: str) -> None:
            payload = json.dumps(
                {"error": {"code": code, "message": message, "request_id": request_id}}
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": status,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(payload)).encode("ascii")),
                        (b"x-request-id", request_id.encode("ascii")),
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": payload})

        if method == "POST" and path == f"{self.api_prefix}/analyse":
            content_type = headers.get(b"content-type", b"").split(b";", 1)[0].strip().lower()
            if content_type != b"application/json":
                status_code = 415
                await respond(
                    415,
                    "UNSUPPORTED_MEDIA_TYPE",
                    "Analysis requests require application/json.",
                )
                self._log(scope, request_id, status_code, start)
                return

        content_length = headers.get(b"content-length")
        if content_length:
            try:
                if int(content_length) > self.max_body_bytes:
                    status_code = 413
                    await respond(413, "REQUEST_TOO_LARGE", "Request body exceeds the configured limit.")
                    self._log(scope, request_id, status_code, start)
                    return
            except ValueError:
                status_code = 400
                await respond(400, "INVALID_CONTENT_LENGTH", "Request body is invalid.")
                self._log(scope, request_id, status_code, start)
                return

        buffered: list[dict[str, Any]] = []
        total = 0
        while True:
            message = await receive()
            buffered.append(message)
            if message["type"] == "http.request":
                body = message.get("body", b"")
                total += len(body)
                if total > self.max_body_bytes:
                    status_code = 413
                    await respond(413, "REQUEST_TOO_LARGE", "Request body exceeds the configured limit.")
                    self._log(scope, request_id, status_code, start)
                    return
                if not message.get("more_body", False):
                    break
            elif message["type"] == "http.disconnect":
                return

        remaining = list(buffered)

        async def replay_receive() -> dict[str, Any]:
            if remaining:
                return remaining.pop(0)
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send_with_context(message: dict[str, Any]) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                existing = list(message.get("headers", []))
                existing.extend(
                    [
                        (b"x-request-id", request_id.encode("ascii")),
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                    ]
                )
                message["headers"] = existing
            await send(message)

        try:
            await self.app(scope, replay_receive, send_with_context)
        finally:
            self._log(scope, request_id, status_code, start)

    def _log(self, scope: dict[str, Any], request_id: str, status_code: int, start: float) -> None:
        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        app = scope.get("app")
        if app is not None:
            telemetry = getattr(app.state, "http_telemetry", None)
            if isinstance(telemetry, dict):
                telemetry["durations"].append(duration_ms)
                telemetry["status_counts"][str(status_code)] = (
                    telemetry["status_counts"].get(str(status_code), 0) + 1
                )
                if status_code < 400:
                    telemetry["success_count"] += 1
                else:
                    telemetry["failed_count"] += 1
        self.logger.info(
            "http_request",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "endpoint": f"{scope.get('method', '')} {scope.get('path', '')}",
                "status_code": status_code,
                "duration_ms": duration_ms,
            },
        )
