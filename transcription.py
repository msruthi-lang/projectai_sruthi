# This module handles the new transcription protocol using speechmatics real-time stt API
import speechmatics
from httpx import HTTPStatusError
import pyaudio
import os
import threading
from queue import Queue

API_KEY = os.getenv("SPEECHMATICS_API_KEY")
LANGUAGE = "en"
CONNECTION_URL = "wss://eu2.rt.speechmatics.com/v2"

SAMPLE_RATE = 16000
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1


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
        self._running = True
    
    def read(self, chunk_size):
        if not self._running:
            return b''
        try:
            return self.stream.read(chunk_size, exception_on_overflow=False)
        except:
            return b''
    
    def stop(self):
        self._running = False
    
    def close(self):
        self._running = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.audio:
            self.audio.terminate()


class TranscriptionManager:
    def __init__(self):
        self.transcript_parts = []
        self.is_running = False
        self.thread = None
        self.mic_stream = None
        self.ws_client = None
        self._lock = threading.Lock()
    
    def _handle_partial_transcript(self, msg):
        pass
    
    def _handle_full_transcript(self, msg):
        transcript = msg['metadata']['transcript']
        with self._lock:
            self.transcript_parts.append(transcript)
    
    def _transcription_worker(self): #thread
        try:
            self.mic_stream = MicrophoneStream()
            self.ws_client = speechmatics.client.WebsocketClient(
                speechmatics.models.ConnectionSettings(
                    url=CONNECTION_URL,
                    auth_token=API_KEY,
                )
            )
            
            self.ws_client.add_event_handler(
                event_name=speechmatics.models.ServerMessageType.AddPartialTranscript,
                event_handler=self._handle_partial_transcript,
            )
            
            self.ws_client.add_event_handler(
                event_name=speechmatics.models.ServerMessageType.AddTranscript,
                event_handler=self._handle_full_transcript,
            )
            
            settings = speechmatics.models.AudioSettings(
                encoding="pcm_s16le",
                sample_rate=SAMPLE_RATE,
                chunk_size=CHUNK_SIZE,
            )
            
            conf = speechmatics.models.TranscriptionConfig(
                operating_point="enhanced",
                language=LANGUAGE,
                enable_partials=True,
                max_delay=1,
            )
            
            self.ws_client.run_synchronously(self.mic_stream, conf, settings)
            
        except HTTPStatusError as e:
            if e.response.status_code == 401:
                print("Invalid API key - Check your SPEECHMATICS_API_KEY environment variable!")
            else:
                print(f"HTTP Error: {e}")
        except Exception as e:
            print(f"Transcription error: {e}")
        finally:
            if self.mic_stream:
                self.mic_stream.close()
    
    def start_streaming(self):
        if self.is_running:
            return
        
        self.is_running = True
        self.transcript_parts = []
        self.thread = threading.Thread(target=self._transcription_worker, daemon=True)
        self.thread.start()
    
    def stop_streaming(self):
        if not self.is_running:
            return self.transcript_parts
        
        self.is_running = False

        if self.mic_stream:
            self.mic_stream.stop()
        
        if self.ws_client:
            try:
                self.ws_client.stop()
            except:
                pass
        
        if self.thread:
            self.thread.join(timeout=2.0)
        
        if self.mic_stream:
            self.mic_stream.close()
        
        with self._lock:
            return self.transcript_parts.copy()
    
    def get_transcript(self):
        with self._lock:
            return self.transcript_parts.copy()


# Standalone test
if __name__ == "__main__":
    print("Starting transcription...")
    print("Press Enter to stop")
    
    manager = TranscriptionManager()
    manager.start_streaming()
    
    try:
        input()
    except KeyboardInterrupt:
        pass
    
    print("Stopping transcription...")
    transcript_parts = manager.stop_streaming()
    
    print("Final Transcript:")
    print(" ".join(transcript_parts))