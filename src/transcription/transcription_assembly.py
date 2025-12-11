# This module runs the live transcription in conjunction with the Streamlit frontend using threads
import assemblyai as aai
from assemblyai.streaming.v3 import (
    BeginEvent,
    StreamingClient,
    StreamingClientOptions,
    StreamingError,
    StreamingEvents,
    StreamingParameters,
    StreamingSessionParameters,
    TerminationEvent,
    TurnEvent,
)
import datetime
import logging
import os
import threading
import time
from typing import List

api_key = os.getenv("ASSEMBLYAI_API_KEY")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TranscriptionManager:
    "Manages Streamlit transcription threads"
    def __init__(self):
        self.session_transcript = []
        self.client = None
        self.is_active = False
        self.lock = threading.Lock()
        
    def on_begin(self, client_instance, event: BeginEvent):
        logger.info(f"Session started: {event.id}")
        
    def on_turn(self, client_instance, event: TurnEvent):
        with self.lock:
            if event.transcript:
                text = event.transcript.strip()
                logger.info(f"User: {text}")

            if event.end_of_turn and not event.turn_is_formatted:
                text = event.transcript.strip()
                if text:
                    self.session_transcript.append(text)
                    logger.info(f"Added to transcript: {text}")

                params = StreamingSessionParameters(format_turns=True)
                client_instance.set_params(params)
    
    def on_terminated(self, client_instance, event: TerminationEvent):
        logger.info(
            f"Session terminated: {event.audio_duration_seconds} seconds of audio processed"
        )
        self.is_active = False
    
    def on_error(self, client_instance, error: StreamingError):
        logger.error(f"Error occurred: {error}")
        self.is_active = False
    
    def start_streaming(self):
        self.is_active = True
        self.session_transcript = []
        
        thread = threading.Thread(target=self._run_stream, daemon=True)
        thread.start()
    
    def _run_stream(self):
        try:
            self.client = StreamingClient(
                StreamingClientOptions(
                    api_key=api_key,
                    api_host="streaming.assemblyai.com",
                )
            )

            self.client.on(StreamingEvents.Begin, self.on_begin)
            self.client.on(StreamingEvents.Turn, self.on_turn)
            self.client.on(StreamingEvents.Termination, self.on_terminated)
            self.client.on(StreamingEvents.Error, self.on_error)

            self.client.connect(
                StreamingParameters(
                    sample_rate=16000,
                    format_turns=True
                )
            )
            self.client.stream(
                aai.extras.MicrophoneStream(sample_rate=16000)
            )
            
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            self.is_active = False
    
    def stop_streaming(self) -> List[str]:
        if self.client:
            try:
                self.client.disconnect(terminate=True)
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
        
        self.is_active = False
        
        with self.lock:
            return self.session_transcript.copy()
    
    def get_transcript(self) -> List[str]:
        with self.lock:
            return self.session_transcript.copy()
    
    def save_transcript(self, output_dir="transcripts") -> str:
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = f"{output_dir}/session_{timestamp}.txt"
        
        with self.lock:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write("\n".join(self.session_transcript))
        
        return filepath


def stream():
    # tests the app locally within a shell
    from emr_conversion import process_transcript
    
    manager = TranscriptionManager()
    print("Starting Transcription")
    manager.start_streaming()
    
    try:
        while manager.is_active:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("Stopping transcription...")
    finally:
        manager.stop_streaming()
        filepath = manager.save_transcript()
        print(f"Transcript saved to: {filepath}")
        process_transcript(filepath)


if __name__ == "__main__":
    stream()