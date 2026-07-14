import os
from openai import OpenAI
import requests
import sounddevice as sd
import soundfile as sf
import numpy as np
from dotenv import load_dotenv

load_dotenv()
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def record_audio(duration=6, samplerate=16000, path="input.wav"):
    audio = sd.rec(
        int(duration * samplerate),
        samplerate=samplerate,
        channels=1,
        dtype='int16'
    )
    sd.wait()
    sf.write(path, audio, samplerate)
    return path

def speech_to_text(audio_path: str) -> str:
    url = "https://api.sarvam.ai/speech-to-text"
    headers = {"api-subscription-key": SARVAM_API_KEY}
    with open(audio_path, "rb") as f:
        files = {"file": ("input.wav", f, "audio/wav")}
        data = {
            "language_code": "en-IN",
            "model": "saarika:v2.5"
        }
        r = requests.post(url, headers=headers, files=files, data=data)
    if r.status_code != 200:
        print(f"STT Error: {r.text}")
        return ""
    return r.json().get("transcript", "")

def text_to_speech(text: str, output_path="response.mp3") -> str:
    response = openai_client.audio.speech.create(
        model="tts-1",
        voice="onyx",
        input=text,
        speed=1.15
    )
    response.stream_to_file(output_path)
    return output_path

def play_audio(path: str):
    os.system(f"afplay {path}")
