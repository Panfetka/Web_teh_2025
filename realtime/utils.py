import time
import json
import requests
from django.conf import settings
try:
    import jwt as PyJWT

    JWT_AVAILABLE = True
except ImportError:
    try:
        import python_jwt as PyJWT

        JWT_AVAILABLE = True
    except ImportError:
        JWT_AVAILABLE = False
        print("Warning: JWT library not found.")

try:
    from centrifuge import Client

    CENTRIFUGO_AVAILABLE = True
except ImportError:
    CENTRIFUGO_AVAILABLE = False
    print("Warning: centrifuge-python not found.")


def generate_centrifuge_token(user_id):
    if not JWT_AVAILABLE:
        return "dummy_token"

    try:
        payload = {
            "sub": str(user_id),
            "exp": int(time.time()) + 3600  # 1 час
        }
        return PyJWT.encode(payload, settings.CENTRIFUGO_HMAC_SECRET, algorithm="HS256")
    except Exception as e:
        print(f"Error generating Centrifugo token: {e}")
        return "error_token"


def publish_to_channel(channel, data):
    if CENTRIFUGO_AVAILABLE:
        try:
            client = Client(f"http://{settings.CENTRIFUGO_URL}/api", settings.CENTRIFUGO_API_KEY)
            client.publish(channel, data)
            return True
        except Exception as e:
            print(f"Error publishing via centrifuge-python: {e}")

    try:
        api_url = f"http://{settings.CENTRIFUGO_URL}/api/publish"

        payload = {
            "channel": channel,
            "data": data
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"apikey {settings.CENTRIFUGO_API_KEY}"
        }

        response = requests.post(
            api_url,
            json=payload,
            headers=headers,
            timeout=5
        )

        if response.status_code == 200:
            print(f"[Centrifugo] Successfully published to {channel}")
            return True
        else:
            print(f"[Centrifugo] Error: {response.status_code}, {response.text}")
            return False

    except Exception as e:
        print(f"[Centrifugo] Error: {e}")
        return False