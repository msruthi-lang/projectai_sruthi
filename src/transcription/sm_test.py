import speechmatics
from speechmatics.models import ConnectionSettings

API_KEY = "YOUR_KEY_HERE"
URL = "wss://eu2.rt.speechmatics.com/v2"

try:
    settings = ConnectionSettings(url=URL, auth_token=API_KEY)
    print("Connecting...")
    ws = speechmatics.client.WebsocketClient(settings)
    ws.connect()
    print("CONNECTED OK!")
except Exception as e:
    print("❌ ERROR:", e)

