import speechmatics
from speechmatics.models import ConnectionSettings, TranscriptionConfig, AudioSettings
from urllib.request import urlopen

API_KEY = "YOUR_SPEECHMATICS_KEY"
URL = "wss://eu2.rt.speechmatics.com/v2"

print("🔌 Testing Real-Time API Connection...")

try:
    settings = ConnectionSettings(url=URL, auth_token=API_KEY)
    ws = speechmatics.client.WebsocketClient(settings)

    print("🔄 Connecting...")

    # dummy input (required by SDK)
    audio = urlopen("https://media-ice.musicradio.com/LBCUKMP3")
    config = TranscriptionConfig(language="en", enable_partials=True)
    audio_settings = AudioSettings()

    ws.run_synchronously(audio, config, audio_settings)

except Exception as e:
    print("❌ ERROR:", e)
