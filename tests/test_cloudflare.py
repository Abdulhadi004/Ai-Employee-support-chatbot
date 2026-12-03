import os
import httpx
from dotenv import load_dotenv

load_dotenv()

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

if not ACCOUNT_ID or not API_TOKEN:
    raise ValueError("Cloudflare Account ID or API Token is missing from .env")

url = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
)

headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

payload = {
    "prompt": "A beautiful futuristic smart office with computers, natural lighting, photorealistic"
}

try:
    response = httpx.post(
        url,
        headers=headers,
        json=payload,
        timeout=120.0
    )

    response.raise_for_status()
    data = response.json()

    if data.get("success") and data.get("result", {}).get("image"):
        print("Cloudflare connection successful!")
        print("Image generation successful!")
        print("Received image data from FLUX.1 Schnell.")
    else:
        print("API responded, but image generation was unsuccessful.")
        print(data)

except httpx.HTTPStatusError as e:
    print("Cloudflare API error:", e.response.status_code)
    print(e.response.text)

except Exception as e:
    print("Connection error:", str(e))