import assemblyai as aai
import os

aai.settings.api_key = "83e9637e17f14f37aa622e34f5560635"

audio_folder = "United-Syn-Med/data/audio"
validation_folder = os.path.join(audio_folder, "validation")

test_audio = os.path.join(validation_folder, os.listdir(validation_folder)[0])


config = aai.TranscriptionConfig(speech_models=["universal"])

transcript = aai.Transcriber(config=config).transcribe(test_audio)
# ground truth: Tramisolp is a veterinary medication that helps eliminate roundworms and lungworms in animals.

if transcript.status == "error":
  raise RuntimeError(f"Transcription failed: {transcript.error}")

print(transcript.text)