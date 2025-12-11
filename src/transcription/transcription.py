import asyncio
import json
import websockets
import threading
import pyaudio
import os
import httpx

# -----------------------------
#   SPEECHMATICS REAL-TIME SETTINGS
# -----------------------------
API_KEY = os.getenv("SPEECHMATICS_API_KEY")  # Your Speechmatics API key
LANGUAGE = "en"

# ✔️ Correct global endpoints
AUTH_URL = "https://api.speechmatics.com/v2/api_keys"
RT_URL = "wss://rt.speechmatics.com/v2"

SAMPLE_RATE = 16000
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1


# -----------------------------
#   JWT TOKEN GENERATOR
# -----------------------------
def get_jwt(api_key):
    """
    Convert Speechmatics API key into a temporary JWT token
    (required for real-time streaming).
    """
    url = f"{AUTH_URL}/{api_key}/authenticate"

    try:
        r = httpx.post(url, timeout=10)
        r.raise_for_status()
        return r.json()["token"]

    except Exception as e:
        print("\n❌ ERROR FETCHING JWT TOKEN")
        print("URL:", url)
        print("Details:", e)
        raise


# -----------------------------
#   MICROPHONE STREAM
# -----------------------------
class MicrophoneStream:
    def __init__(self):
        self.audio = pyaudio.PyAudio()
        self.stream = self.audio.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )
        self.running = True

    def read(self):
        if not self.running:
            return b""
        try:
            return self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
        except Exception:
            return b""

    def stop(self):
        self.running = False

    def close(self):
        try:
            self.stream.stop_stream()
            self.stream.close()
        except:
            pass
        try:
            self.audio.terminate()
        except:
            pass


# -----------------------------
#   TRANSCRIPTION MANAGER (ASYNC)
# -----------------------------
class TranscriptionManager:
    def __init__(self):
        self.transcript_parts = []
        self.partial = ""
        self.running = False
        self.thread = None
        self.ws = None
        self.mic = None

    async def send_audio(self):
        while self.running:
            data = self.mic.read()
            if data:
                try:
                    await self.ws.send(data)
                except:
                    break
            await asyncio.sleep(0.01)

    async def receive_msgs(self):
        async for message in self.ws:
            msg = json.loads(message)

            # PARTIAL TRANSCRIPT
            if msg.get("message") == "AddPartialTranscript":
                try:
                    self.partial = msg["results"][0]["alternatives"][0]["content"]
                except:
                    pass

            # FINAL TRANSCRIPT
            if msg.get("message") == "AddTranscript":
                try:
                    text = msg["results"][0]["alternatives"][0]["content"]
                    self.transcript_parts.append(text)
                    self.partial = ""
                except:
                    pass

    async def stream_main(self):
        # Get temporary JWT
        jwt_token = get_jwt(API_KEY)

        # Build streaming URL
        params = {
            "jwt": jwt_token,
            "lang": LANGUAGE,
            "enable_partials": "true",
            "format": "2.1"
        }
        url = RT_URL + "?" + "&".join(f"{k}={v}" for k, v in params.items())

        print("\n🔗 Connecting to:", url)

        async with websockets.connect(url) as ws:
            self.ws = ws
            self.mic = MicrophoneStream()

            # Start recognition
            start_msg = {
                "message": "StartRecognition",
                "audio_format": {"type": "raw", "sample_rate": SAMPLE_RATE},
                "transcription_config": {"language": LANGUAGE, "enable_partials": True}
            }
            await ws.send(json.dumps(start_msg))

            sender = asyncio.create_task(self.send_audio())
            receiver = asyncio.create_task(self.receive_msgs())

            await receiver
            sender.cancel()

    def _thread_target(self):
        asyncio.run(self.stream_main())

    def start_streaming(self):
        if self.running:
            return

        self.running = True
        self.transcript_parts = []
        self.partial = ""

        self.thread = threading.Thread(target=self._thread_target, daemon=True)
        self.thread.start()

    def stop_streaming(self):
        self.running = False

        if self.mic:
            self.mic.stop()

        if self.ws:
            try:
                asyncio.run(self.ws.close())
            except:
                pass

        if self.thread:
            self.thread.join(timeout=1)

        return self.transcript_parts

    def get_transcript(self):
        if self.partial:
            return self.transcript_parts + [self.partial]
        return self.transcript_parts
