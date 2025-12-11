# Uses OpenAI API to do emr json extraction on transcripts.
# Other approach: assemblyai entity recognition/assemblyai llm
import json
import os
from pathlib import Path
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

OUTPUT_DIR = "emr_json"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def generate_prompt(transcript):
    return f"""
You are a clinical assistant extracting structured medical information
from raw patient doctor conversation transcripts.

Return ONLY valid JSON in this schema:

{{
  "general_info": {{
    "patient_name": "",
    "age": "",
    "gender": ""
  }},
  "medical_history": {{
    "conditions": [],
    "surgeries": [],
    "allergies": []
  }},
  "medications": {{
    "current": [],
    "past": []
  }}
}}

If information is missing, set empty strings or empty arrays.
Be accurate and do not hallucinate.

Transcript: {transcript}
"""

def convert_transcript_to_emr(transcript: str) -> dict:
    response = client.responses.create(
        model="gpt-5-mini",
        input=generate_prompt(transcript)
    )
    output = response.output_text
    print(output)
    return json.loads(output)

def process_transcript(file: str):
    # file should be in the format transcripts/filename.txt
    with open(file, "r", encoding="utf-8") as f:
        transcript = f.read()
        emr_json = convert_transcript_to_emr(transcript)
        out_path = file.replace("txt", "json").replace("transcripts", "emr_json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(emr_json, f, indent=4)


if __name__ == "__main__":
    test = r"transcripts/session_20251201_022643.txt"
    process_transcript(test)
