# This module holds the bulk of the code for the streamlit app wrapper
import streamlit as st
import json
from datetime import datetime
from transcription import TranscriptionManager  # Changed import
from emr_conversion import convert_transcript_to_emr
import os

os.makedirs("transcripts", exist_ok=True)
os.makedirs("emr_json", exist_ok=True)

if 'transcript_text' not in st.session_state:
    st.session_state.transcript_text = []
if 'emr_data' not in st.session_state:
    st.session_state.emr_data = None
if 'is_recording' not in st.session_state:
    st.session_state.is_recording = False
if 'transcription_manager' not in st.session_state:
    st.session_state.transcription_manager = None

def save_transcript(transcript_list):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = f"transcripts/session_{timestamp}.txt"
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(transcript_list))
    
    return filepath

def save_emr_json(emr_data, transcript_filename):
    json_filename = transcript_filename.replace("txt", "json").replace("transcripts", "emr_json")
    
    with open(json_filename, "w", encoding="utf-8") as f:
        json.dump(emr_data, f, indent=4)
    
    return json_filename

st.set_page_config(page_title="Speech to EMR", page_icon="🏥", layout="wide")
st.title("Speech to EMR Conversion")
st.markdown("Real-time speech to EMR tool powered by Speechmatics")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Transcript")
    if st.button("Start Recording" if not st.session_state.is_recording else "Stop Recording", 
                 type="primary", use_container_width=True):
        if not st.session_state.is_recording:
            # Start recording
            st.session_state.is_recording = True
            st.session_state.transcript_text = []
            st.session_state.transcription_manager = TranscriptionManager()
            st.session_state.transcription_manager.start_streaming()
            st.rerun()
        else:
            # Stop recording
            st.session_state.is_recording = False
            if st.session_state.transcription_manager:
                transcript_parts = st.session_state.transcription_manager.stop_streaming()
                st.session_state.transcript_text = transcript_parts
                st.session_state.transcription_manager = None
                
                # Automatically run EMR json conversion from emr_conversion.py
                if transcript_parts:
                    full_transcript = "\n".join(transcript_parts)
                    emr_data = convert_transcript_to_emr(full_transcript)
                    
                    if emr_data:
                        st.session_state.emr_data = emr_data
                        
                        # Save files
                        transcript_file = save_transcript(transcript_parts)
                        json_file = save_emr_json(emr_data, transcript_file)
            st.rerun()
    
    transcript_container = st.container(height=400, border=True)
    with transcript_container:
        if st.session_state.is_recording and st.session_state.transcription_manager:
            current_transcript = st.session_state.transcription_manager.get_transcript()
            if current_transcript:
                st.markdown(" ".join(current_transcript))
            else:
                st.info("Recording...")
        elif st.session_state.transcript_text:
            st.markdown(" ".join(st.session_state.transcript_text))
        else:
            st.info("Click 'Start Recording' to begin transcription")
    
    # Auto-refresh while recording
    if st.session_state.is_recording:
        import time
        time.sleep(0.5)
        st.rerun()

with col2:
    st.subheader("EMR Data")
    
    emr_container = st.container(height=400, border=True)
    with emr_container:
        if st.session_state.emr_data:
            st.markdown("### General Information")
            gen_info = st.session_state.emr_data.get("general_info", {})
            st.write(f"**Name:** {gen_info.get('patient_name', 'N/A')}")
            st.write(f"**Age:** {gen_info.get('age', 'N/A')}")
            st.write(f"**Gender:** {gen_info.get('gender', 'N/A')}")
            
            st.markdown("### Medical History")
            med_history = st.session_state.emr_data.get("medical_history", {})
            conditions = med_history.get("conditions", [])
            st.write(f"**Conditions:** {', '.join(conditions) if conditions else 'None'}") 
            surgeries = med_history.get("surgeries", [])
            st.write(f"**Surgeries:** {', '.join(surgeries) if surgeries else 'None'}")
            allergies = med_history.get("allergies", [])
            st.write(f"**Allergies:** {', '.join(allergies) if allergies else 'None'}")
            
            st.markdown("### Medications")
            medications = st.session_state.emr_data.get("medications", {})
            current = medications.get("current", [])
            st.write(f"**Current:** {', '.join(current) if current else 'None'}")
            past = medications.get("past", [])
            st.write(f"**Past:** {', '.join(past) if past else 'None'}")
            st.download_button(
                label="Download EMR JSON",
                data=json.dumps(st.session_state.emr_data, indent=4),
                file_name=f"emr_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                use_container_width=True
            )
        else:
            st.info("EMR data will appear here after conversion")

with st.expander("How to use app"):
    st.markdown("""
    1. Click **Start Recording** to begin capturing audio, the app will automatically record and convert your speech into text.
    2. Click **Stop Recording** when finished. The EMR json will be automatically extracted from the transcript.
    3. Review the extracted EMR data and download if needed
    
    **Note:** This demo requires valid API keys for both OpenAI and Speechmatics set as environment variables.
    - Set `SPEECHMATICS_API_KEY` for transcription
    - Set `OPENAI_API_KEY` for EMR conversion
    """)