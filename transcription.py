# This module runs the live transcription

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
from typing import Type
from emr_conversion import process_transcript

api_key = "83e9637e17f14f37aa622e34f5560635"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

session_transcript = []

def on_begin(self: Type[StreamingClient], event: BeginEvent):
    print(f"Session started: {event.id}")

def on_turn(self: Type[StreamingClient], event: TurnEvent):
    global session_transcript
    if event.transcript:
        text = event.transcript.strip()
        print(f"User: {text}")

    if event.end_of_turn and not event.turn_is_formatted:
        text = event.transcript.strip()
        # print("Transcription:", text)
        session_transcript.append(text)

        params = StreamingSessionParameters(format_turns=True)
        self.set_params(params)

def on_terminated(self: Type[StreamingClient], event: TerminationEvent):
    print(
        f"Session terminated: {event.audio_duration_seconds} seconds of audio processed"
    )

def on_error(self: Type[StreamingClient], error: StreamingError):
    print(f"Error occurred: {error}")

def save_transcript():
    global session_transcript

    if not os.path.exists("transcripts"):
        os.makedirs("transcripts")

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = f"transcripts/session_{timestamp}.txt"

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(session_transcript))
    
    return filepath

def main():
    client = StreamingClient(
        StreamingClientOptions(
            api_key=api_key,
            api_host="streaming.assemblyai.com",
        )
    )

    client.on(StreamingEvents.Begin, on_begin)
    client.on(StreamingEvents.Turn, on_turn)
    client.on(StreamingEvents.Termination, on_terminated)
    client.on(StreamingEvents.Error, on_error)

    client.connect(
        StreamingParameters(
            sample_rate = 16000,
            format_turns = True
        )
    )

    try:
        client.stream(
            aai.extras.MicrophoneStream(sample_rate=16000)
        )
    finally:
        client.disconnect(terminate=True)
        transcript = save_transcript()
        process_transcript(transcript)

if __name__ == "__main__":
    main()
