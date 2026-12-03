QUOTA_ERROR_MESSAGE = (
    "Image generation quota has been reached. Please try again later."
)
AUTHENTICATION_ERROR_MESSAGE = (
    "Image generation service authentication failed."
)
CONNECTION_ERROR_MESSAGE = (
    "Unable to connect to the image-generation service."
)
TIMEOUT_ERROR_MESSAGE = (
    "Image generation took too long. Please try again."
)
PROVIDER_ERROR_MESSAGE = (
    "Image generation is temporarily unavailable."
)


def _extract_error_details(payload):
    messages = []
    codes = []

    def collect(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "code" and item is not None:
                    codes.append(str(item).lower())
                elif key == "message" and isinstance(item, str):
                    messages.append(item.lower())
                elif key in {"errors", "error", "messages", "result"}:
                    collect(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                collect(item)
        elif isinstance(value, str):
            messages.append(value.lower())

    collect(payload)
    return messages, codes


def classify_cloudflare_failure(status_code, payload=None):
    messages, codes = _extract_error_details(payload)

    if status_code in (408, 524):
        return "timeout", TIMEOUT_ERROR_MESSAGE

    quota_indicators = (
        "quota",
        "neuron",
        "rate limit",
        "too many requests",
        "insufficient credit",
        "credits exhausted",
        "credits depleted",
        "account limit",
        "limit exceeded",
        "limit has been reached"
    )
    if status_code == 429 or any(
        indicator in message
        for message in messages
        for indicator in quota_indicators
    ):
        return "quota", QUOTA_ERROR_MESSAGE

    authentication_indicators = (
        "authentication",
        "invalid api key",
        "invalid api token",
        "expired api token",
        "invalid token"
    )
    if (
        status_code in (401, 403)
        or "10000" in codes
        or any(
            indicator in message
            for message in messages
            for indicator in authentication_indicators
        )
    ):
        return "authentication", AUTHENTICATION_ERROR_MESSAGE

    return "provider", PROVIDER_ERROR_MESSAGE
