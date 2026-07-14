import os
import numpy as np
import sounddevice as sd
import soundfile as sf
import webrtcvad
import collections
from voice import speech_to_text, text_to_speech, play_audio
from brain import chat_with_friday

SAMPLE_RATE = 16000
FRAME_DURATION = 30
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION / 1000)
PADDING_DURATION = 600
NUM_PADDING_FRAMES = int(PADDING_DURATION / FRAME_DURATION)

def record_until_silence():
    vad = webrtcvad.Vad(2)
    ring_buffer = collections.deque(maxlen=NUM_PADDING_FRAMES)
    triggered = False
    voiced_frames = []

    print("\n👂 Listening...")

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
                    print("🎙️  Speaking detected...")
                    voiced_frames.extend([f for f, s in ring_buffer])
                    ring_buffer.clear()
            else:
                voiced_frames.append(frame_bytes)
                ring_buffer.append((frame_bytes, is_speech))
                num_unvoiced = len([f for f, s in ring_buffer if not s])
                if num_unvoiced > 0.9 * ring_buffer.maxlen:
                    print("✅ Got it! Processing...")
                    break

    audio_data = b"".join(voiced_frames)
    audio_np = np.frombuffer(audio_data, dtype=np.int16)
    sf.write("input.wav", audio_np, SAMPLE_RATE)
    return "input.wav"

def main():
    print("\n" + "="*50)
    print("   J.A.R.V.I.S - Personal AI Assistant")
    print("   Just A Rather Very Intelligent System")
    print("="*50 + "\n")

    history = []

    intro = "JARVIS online. Good to see you. I am listening."
    print(f"JARVIS: {intro}\n")
    tts = text_to_speech(intro)
    play_audio(tts)

    while True:
        try:
            audio_path = record_until_silence()
            user_text = speech_to_text(audio_path)

            if not user_text or not user_text.strip():
                continue

            print(f"You: {user_text}")

            result = chat_with_friday(user_text, history)

            if result is None:
                continue

            reply, history = result
            print(f"JARVIS: {reply}\n")

            tts_path = text_to_speech(reply)
            play_audio(tts_path)

        except KeyboardInterrupt:
            farewell = "Goodbye. JARVIS signing off."
            print(f"\nJARVIS: {farewell}")
            tts = text_to_speech(farewell)
            play_audio(tts)
            break

if __name__ == "__main__":
    main()
