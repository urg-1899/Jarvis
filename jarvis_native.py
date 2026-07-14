import webview
import threading
import os
import numpy as np
import sounddevice as sd
import soundfile as sf
import webrtcvad
import collections
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from voice import speech_to_text, text_to_speech
from brain import chat_with_friday

SAMPLE_RATE = 16000
FRAME_DURATION = 30
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION / 1000)
PADDING_DURATION = 600
NUM_PADDING_FRAMES = int(PADDING_DURATION / FRAME_DURATION)

history = []
status = {"state": "idle", "transcript": "", "reply": ""}

def record_until_silence():
    vad = webrtcvad.Vad(2)
    ring_buffer = collections.deque(maxlen=NUM_PADDING_FRAMES)
    triggered = False
    voiced_frames = []
    with sd.RawInputStream(samplerate=SAMPLE_RATE, channels=1,
                           dtype='int16', blocksize=FRAME_SIZE) as stream:
        while True:
            frame, _ = stream.read(FRAME_SIZE)
            frame_bytes = bytes(frame)
            is_speech = vad.is_speech(frame_bytes, SAMPLE_RATE)
            if not triggered:
                ring_buffer.append((frame_bytes, is_speech))
                num_voiced = len([f for f, s in ring_buffer if s])
                if num_voiced > 0.8 * ring_buffer.maxlen:
                    triggered = True
                    voiced_frames.extend([f for f, s in ring_buffer])
                    ring_buffer.clear()
            else:
                voiced_frames.append(frame_bytes)
                ring_buffer.append((frame_bytes, is_speech))
                num_unvoiced = len([f for f, s in ring_buffer if not s])
                if num_unvoiced > 0.9 * ring_buffer.maxlen:
                    break
    audio_data = b"".join(voiced_frames)
    audio_np = np.frombuffer(audio_data, dtype=np.int16)
    sf.write("input.wav", audio_np, SAMPLE_RATE)
    return "input.wav"

def jarvis_loop():
    global history, status
    import time
    time.sleep(2)

    status["state"] = "speaking"
    status["reply"] = "JARVIS online. Good to see you. I am listening."
    tts = text_to_speech("JARVIS online. Good to see you. I am listening.")
    os.system(f"afplay {tts}")

    while True:
        try:
            status["state"] = "listening"
            status["transcript"] = ""
            status["reply"] = ""

            audio_path = record_until_silence()

            status["state"] = "processing"
            user_text = speech_to_text(audio_path)

            if not user_text or not user_text.strip():
                status["state"] = "listening"
                continue

            status["transcript"] = user_text

            result = chat_with_friday(user_text, history)
            if result is None:
                status["state"] = "listening"
                continue

            reply, history = result
            status["reply"] = reply
            status["state"] = "speaking"

            tts_path = text_to_speech(reply)
            os.system(f"afplay {tts_path}")

            status["state"] = "listening"

        except Exception as e:
            print(f"Error: {e}")
            status["state"] = "listening"

class JarvisHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(status).encode())
        else:
            self.send_response(404)
            self.end_headers()

def start_server():
    server = HTTPServer(("localhost", 8765), JarvisHandler)
    server.serve_forever()

if __name__ == "__main__":
    # Start backend threads
    threading.Thread(target=start_server, daemon=True).start()
    threading.Thread(target=jarvis_loop, daemon=True).start()

    # Launch native window with your exact HTML UI
    window = webview.create_window(
        "J.A.R.V.I.S",
        url="friday_dashboard.html",
        width=1100,
        height=700,
        resizable=True,
        frameless=True,        # No title bar = pure app feel
        easy_drag=True,        # Drag window anywhere
        background_color="#020c14"
    )
    webview.start()
