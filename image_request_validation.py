from starlette.responses import JSONResponse


MAX_IMAGE_GENERATION_BODY_BYTES = 32 * 1024


class ImageGenerationBodyLimitMiddleware:
    def __init__(self, app, max_body_bytes=MAX_IMAGE_GENERATION_BODY_BYTES):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"].rstrip("/") != "/generate-image"
        ):
            await self.app(scope, receive, send)
            return

        headers = scope.get("headers", [])
        content_lengths = [
            value
            for name, value in headers
            if name.lower() == b"content-length"
        ]
        transfer_encodings = [
            value
            for name, value in headers
            if name.lower() == b"transfer-encoding"
        ]

        if len(content_lengths) > 1 or (
            content_lengths and transfer_encodings
        ):
            await self._reject(scope, receive, send, 400, "Malformed request.")
            return

        declared_length = None
        if content_lengths:
            raw_length = content_lengths[0]
            if not raw_length.isdigit():
                await self._reject(
                    scope,
                    receive,
                    send,
                    400,
                    "Malformed request."
                )
                return

            declared_length = int(raw_length)
            if declared_length > self.max_body_bytes:
                await self._reject(
                    scope,
                    receive,
                    send,
                    413,
                    "Image-generation request body is too large."
                )
                return

        request_messages = []
        body_size = 0
        disconnected = False

        while True:
            message = await receive()
            request_messages.append(message)

            if message["type"] == "http.disconnect":
                disconnected = True
                break

            if message["type"] != "http.request":
                break

            body_size += len(message.get("body", b""))
            if body_size > self.max_body_bytes:
                await self._reject(
                    scope,
                    receive,
                    send,
                    413,
                    "Image-generation request body is too large."
                )
                return

            if not message.get("more_body", False):
                break

        if (
            declared_length is not None
            and not disconnected
            and body_size != declared_length
        ):
            await self._reject(scope, receive, send, 400, "Malformed request.")
            return

        async def replay_request():
            if request_messages:
                return request_messages.pop(0)
            return await receive()

        await self.app(scope, replay_request, send)

    @staticmethod
    async def _reject(scope, receive, send, status_code, detail):
        response = JSONResponse(
            status_code=status_code,
            content={"detail": detail}
        )
        await response(scope, receive, send)
