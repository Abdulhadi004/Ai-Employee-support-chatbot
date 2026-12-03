import unittest

from image_request_validation import ImageGenerationBodyLimitMiddleware


class ImageGenerationBodyLimitTests(unittest.IsolatedAsyncioTestCase):
    async def _send_request(self, headers, messages, max_body_bytes=8):
        app_called = False
        received_body = bytearray()
        sent_messages = []
        message_iterator = iter(messages)

        async def receive():
            return next(message_iterator)

        async def send(message):
            sent_messages.append(message)

        async def app(scope, app_receive, send):
            nonlocal app_called
            app_called = True
            while True:
                message = await app_receive()
                if message["type"] == "http.disconnect":
                    break
                received_body.extend(message.get("body", b""))
                if not message.get("more_body", False):
                    break
            await send({
                "type": "http.response.start",
                "status": 200,
                "headers": []
            })
            await send({
                "type": "http.response.body",
                "body": b"ok"
            })

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/generate-image",
            "headers": headers
        }
        middleware = ImageGenerationBodyLimitMiddleware(
            app,
            max_body_bytes=max_body_bytes
        )
        await middleware(scope, receive, send)
        return app_called, received_body, sent_messages

    async def test_declared_oversized_body_is_rejected_before_endpoint(self):
        app_called, _, response = await self._send_request(
            [(b"content-length", b"9")],
            [{"type": "http.request", "body": b"too large"}]
        )

        self.assertFalse(app_called)
        self.assertEqual(response[0]["status"], 413)

    async def test_streamed_oversized_body_is_rejected(self):
        app_called, _, response = await self._send_request(
            [],
            [
                {"type": "http.request", "body": b"12345", "more_body": True},
                {"type": "http.request", "body": b"6789"}
            ]
        )

        self.assertFalse(app_called)
        self.assertEqual(response[0]["status"], 413)

    async def test_valid_body_is_replayed_to_endpoint(self):
        body = b'{"prompt":"a cat"}'
        app_called, received_body, response = await self._send_request(
            [(b"content-length", str(len(body)).encode("ascii"))],
            [{"type": "http.request", "body": body}],
            max_body_bytes=len(body)
        )

        self.assertTrue(app_called)
        self.assertEqual(received_body, body)
        self.assertEqual(response[0]["status"], 200)

    async def test_malformed_content_length_is_rejected(self):
        app_called, _, response = await self._send_request(
            [(b"content-length", b"unknown")],
            []
        )

        self.assertFalse(app_called)
        self.assertEqual(response[0]["status"], 400)


if __name__ == "__main__":
    unittest.main()
