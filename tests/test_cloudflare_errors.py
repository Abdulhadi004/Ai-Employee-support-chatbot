import unittest

from cloudflare_errors import (
    AUTHENTICATION_ERROR_MESSAGE,
    CONNECTION_ERROR_MESSAGE,
    PROVIDER_ERROR_MESSAGE,
    QUOTA_ERROR_MESSAGE,
    TIMEOUT_ERROR_MESSAGE,
    classify_cloudflare_failure
)


class CloudflareFailureClassificationTests(unittest.TestCase):
    def test_http_429_is_reported_as_quota_exhaustion(self):
        category, message = classify_cloudflare_failure(429)

        self.assertEqual(category, "quota")
        self.assertEqual(message, QUOTA_ERROR_MESSAGE)

    def test_account_neurons_quota_is_detected_from_provider_errors(self):
        category, message = classify_cloudflare_failure(
            400,
            {
                "success": False,
                "errors": [{
                    "code": 2000,
                    "message": "The free Neurons account limit has been reached."
                }]
            }
        )

        self.assertEqual(category, "quota")
        self.assertEqual(message, QUOTA_ERROR_MESSAGE)

    def test_quota_is_detected_from_plain_text_provider_error(self):
        category, message = classify_cloudflare_failure(
            400,
            "The account has reached its free Neurons quota."
        )

        self.assertEqual(category, "quota")
        self.assertEqual(message, QUOTA_ERROR_MESSAGE)

    def test_authentication_status_returns_safe_message(self):
        category, message = classify_cloudflare_failure(
            401,
            {"errors": [{"message": "Invalid API token: secret-value"}]}
        )

        self.assertEqual(category, "authentication")
        self.assertEqual(message, AUTHENTICATION_ERROR_MESSAGE)
        self.assertNotIn("secret-value", message)

    def test_http_timeout_returns_timeout_message(self):
        category, message = classify_cloudflare_failure(524)

        self.assertEqual(category, "timeout")
        self.assertEqual(message, TIMEOUT_ERROR_MESSAGE)

    def test_unrecognized_provider_failure_is_generic(self):
        category, message = classify_cloudflare_failure(
            500,
            {"errors": [{"message": "internal details"}]}
        )

        self.assertEqual(category, "provider")
        self.assertEqual(message, PROVIDER_ERROR_MESSAGE)

    def test_http_403_without_quota_error_is_authentication_failure(self):
        category, message = classify_cloudflare_failure(403)

        self.assertEqual(category, "authentication")
        self.assertEqual(message, AUTHENTICATION_ERROR_MESSAGE)

    def test_connection_message_is_safe(self):
        self.assertEqual(
            CONNECTION_ERROR_MESSAGE,
            "Unable to connect to the image-generation service."
        )


if __name__ == "__main__":
    unittest.main()
