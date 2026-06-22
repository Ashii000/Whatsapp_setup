import os
import httpx
from core.rate_limiter import meta_limiter
from dotenv import load_dotenv

# Load Meta Credentials from .env
load_dotenv(dotenv_path="config/.env")
META_API_URL = os.getenv("META_API_URL", "https://graph.facebook.com/v18.0/")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")

async def send_whatsapp_message(to_number: str, message_text: str):
    """
    Sends a text message back to the user via Meta Cloud API.
    Guarded by the rate limiter to completely eliminate ban risks.
    """
    # Wait if we are sending too many messages at the exact same millisecond
    await meta_limiter.wait()
    
    url = f"{META_API_URL}{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message_text}
    }
    
    # Use Async HTTP Client for non-blocking high speed requests
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"❌ WhatsApp API Error for {to_number}: {e.response.text}")
            return None