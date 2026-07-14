import tkinter as tk
import tkinter.font as tkfont
import threading
import math
import time
import os
import numpy as np
import sounddevice as sd
import soundfile as sf
import webrtcvad
import collections
from voice import speech_to_text, text_to_speech
from brain import chat_with_friday

SAMPLE_RATE = 16000
FRAME_DURATION = 30
FRAME_SIZE = int(SAMPLE_RATE * FRAME_DURATION / 1000)
PADDING_DURATION = 600
NUM_PADDING_FRAMES = int(PADDING_DURATION / FRAME_DURATION)

history = []
state = {"current": "idle"}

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

class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("J.A.R.V.I.S")
        self.root.geometry("900x650")
        self.root.configure(bg="#020c14")
        self.root.resizable(False, False)

        self.state = "idle"
        self.msg_count = 0
        self.start_time = time.time()
        self.wave_phase = 0
        self.orb_phase = 0
        self.running = True

        self.build_ui()
        self.animate()

        threading.Thread(target=self.jarvis_loop, daemon=True).start()
        self.update_uptime()

    def build_ui(self):
        # Title
        title_font = tkfont.Font(family="Courier", size=13, weight="bold")
        sub_font = tkfont.Font(family="Courier", size=9)
        label_font = tkfont.Font(family="Courier", size=10)
        text_font = tkfont.Font(family="Courier", size=13)
        stat_font = tkfont.Font(family="Courier", size=18, weight="bold")

        tk.Label(self.root, text="J · A · R · V · I · S",
                 bg="#020c14", fg="#2a6a7a",
                 font=title_font).place(x=450, y=22, anchor="center")

        tk.Label(self.root, text="JUST A RATHER VERY INTELLIGENT SYSTEM",
                 bg="#020c14", fg="#1a3a44",
                 font=sub_font).place(x=450, y=42, anchor="center")

        # Canvas for orb + waveform
        self.canvas = tk.Canvas(self.root, width=900, height=280,
                                bg="#020c14", highlightthickness=0)
        self.canvas.place(x=0, y=60)

        # Orb rings
        cx, cy = 450, 130
        self.ring1 = self.canvas.create_oval(cx-100, cy-100, cx+100, cy+100,
                                              outline="#0a3a4a", width=1)
        self.ring2 = self.canvas.create_oval(cx-80, cy-80, cx+80, cy+80,
                                             outline="#0a3a4a", width=1)
        self.ring3 = self.canvas.create_oval(cx-60, cy-60, cx+60, cy+60,
                                             outline="#0a3a4a", width=1)

        # Orb glow layers
        self.glow3 = self.canvas.create_oval(cx-55, cy-55, cx+55, cy+55,
                                              fill="#001830", outline="")
        self.glow2 = self.canvas.create_oval(cx-45, cy-45, cx+45, cy+45,
                                              fill="#002845", outline="")
        self.glow1 = self.canvas.create_oval(cx-35, cy-35, cx+35, cy+35,
                                              fill="#004870", outline="")
        self.orb = self.canvas.create_oval(cx-28, cy-28, cx+28, cy+28,
                                           fill="#00b4e6", outline="#00e5ff", width=1)

        # Status label on canvas
        self.status_text = self.canvas.create_text(cx, cy+115,
                                                    text="INITIALIZING",
                                                    fill="#2a6a7a",
                                                    font=tkfont.Font(family="Courier", size=10, weight="bold"))

        # Waveform bars
        self.bars = []
        num_bars = 60
        bar_w = 4
        gap = 3
        total_w = num_bars * (bar_w + gap)
        start_x = (900 - total_w) // 2
        for i in range(num_bars):
            x = start_x + i * (bar_w + gap)
            bar = self.canvas.create_rectangle(x, 230, x+bar_w, 233,
                                               fill="#0a3a4a", outline="")
            self.bars.append(bar)

        # Grid lines on canvas (decorative)
        for x in range(0, 900, 40):
            self.canvas.create_line(x, 0, x, 280, fill="#040f18", width=1)
        for y in range(0, 280, 40):
            self.canvas.create_line(0, y, 900, y, fill="#040f18", width=1)

        # Corner decorators
        self.draw_corners()

        # YOU label
        tk.Label(self.root, text="YOU", bg="#020c14", fg="#006630",
                 font=label_font).place(x=30, y=348)
        self.you_box = tk.Text(self.root, width=100, height=2,
                               bg="#010a0f", fg="#00dd77",
                               font=text_font,
                               bd=0, highlightthickness=1,
                               highlightbackground="#002a15",
                               insertbackground="#00dd77",
                               wrap="word", state="disabled")
        self.you_box.place(x=30, y=368, width=840, height=50)

        # JARVIS label
        tk.Label(self.root, text="JARVIS", bg="#020c14", fg="#005566",
                 font=label_font).place(x=30, y=432)
        self.jarvis_box = tk.Text(self.root, width=100, height=3,
                                   bg="#010a0f", fg="#7ee8fa",
                                   font=text_font,
                                   bd=0, highlightthickness=1,
                                   highlightbackground="#002233",
                                   insertbackground="#7ee8fa",
                                   wrap="word", state="disabled")
        self.jarvis_box.place(x=30, y=452, width=840, height=70)

        # Bottom stats
        self.msg_label = tk.Label(self.root, text="0", bg="#020c14",
                                   fg="#00e5ff",
                                   font=stat_font)
        self.msg_label.place(x=220, y=548, anchor="center")
        tk.Label(self.root, text="EXCHANGES", bg="#020c14", fg="#1a3a44",
                 font=sub_font).place(x=220, y=572, anchor="center")

        self.uptime_label = tk.Label(self.root, text="00:00", bg="#020c14",
                                      fg="#00e5ff", font=stat_font)
        self.uptime_label.place(x=450, y=548, anchor="center")
        tk.Label(self.root, text="UPTIME", bg="#020c14", fg="#1a3a44",
                 font=sub_font).place(x=450, y=572, anchor="center")

        self.state_label = tk.Label(self.root, text="BOOT", bg="#020c14",
                                     fg="#00e5ff", font=stat_font)
        self.state_label.place(x=680, y=548, anchor="center")
        tk.Label(self.root, text="STATUS", bg="#020c14", fg="#1a3a44",
                 font=sub_font).place(x=680, y=572, anchor="center")

        # Dividers
        tk.Frame(self.root, bg="#0a2a35", width=1, height=40).place(x=335, y=538)
        tk.Frame(self.root, bg="#0a2a35", width=1, height=40).place(x=565, y=538)

    def draw_corners(self):
        c = self.canvas
        # Top left
        c.create_line(0, 40, 0, 0, 40, 0, fill="#0a4a5a", width=1)
        c.create_oval(-3, -3, 6, 6, fill="#00e5ff", outline="")
        # Top right
        c.create_line(900, 40, 900, 0, 860, 0, fill="#0a4a5a", width=1)
        c.create_oval(894, -3, 903, 6, fill="#00e5ff", outline="")
        # Bottom left
        c.create_line(0, 240, 0, 280, 40, 280, fill="#0a4a5a", width=1)
        # Bottom right
        c.create_line(900, 240, 900, 280, 860, 280, fill="#0a4a5a", width=1)

    def set_text(self, widget, text):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert("1.0", text)
        widget.config(state="disabled")

    def set_state(self, new_state, transcript="", reply=""):
        self.state = new_state
        labels = {"idle": "STANDBY", "listening": "LISTENING",
                  "processing": "PROCESSING", "speaking": "SPEAKING"}
        self.canvas.itemconfig(self.status_text,
                               text=labels.get(new_state, new_state.upper()))
        self.state_label.config(text=labels.get(new_state, new_state.upper())[:6])

        if transcript:
            self.set_text(self.you_box, transcript)
            self.msg_count += 1
            self.msg_label.config(text=str(self.msg_count))

        if reply:
            self.set_text(self.jarvis_box, reply)

    def animate(self):
        if not self.running:
            return

        self.wave_phase += 0.08
        self.orb_phase += 0.05
        cx, cy = 450, 130

        # Orb color based on state
        if self.state == "listening":
            orb_color = "#00dd77"
            glow1_color = "#003a20"
            glow2_color = "#005530"
            ring_color = "#004a30"
            bar_color = "#00dd77"
        elif self.state == "processing":
            orb_color = "#ffaa00"
            glow1_color = "#3a2000"
            glow2_color = "#552f00"
            ring_color = "#4a3000"
            bar_color = "#ffaa00"
        elif self.state == "speaking":
            orb_color = "#ff3388"
            glow1_color = "#3a0020"
            glow2_color = "#550030"
            ring_color = "#4a0030"
            bar_color = "#ff3388"
        else:
            orb_color = "#00b4e6"
            glow1_color = "#004870"
            glow2_color = "#002845"
            ring_color = "#0a3a4a"
            bar_color = "#0a4a5a"

        # Pulse orb size
        pulse = math.sin(self.orb_phase) * 4
        if self.state == "speaking":
            pulse = math.sin(self.orb_phase * 3) * 8
        elif self.state == "listening":
            pulse = math.sin(self.orb_phase * 1.5) * 5

        r = 28 + pulse
        self.canvas.coords(self.orb,
                           cx-r, cy-r, cx+r, cy+r)
        self.canvas.coords(self.glow1,
                           cx-r-7, cy-r-7, cx+r+7, cy+r+7)
        self.canvas.coords(self.glow2,
                           cx-r-17, cy-r-17, cx+r+17, cy+r+17)
        self.canvas.coords(self.glow3,
                           cx-r-27, cy-r-27, cx+r+27, cy+r+27)

        self.canvas.itemconfig(self.orb, fill=orb_color, outline=orb_color)
        self.canvas.itemconfig(self.glow1, fill=glow1_color)
        self.canvas.itemconfig(self.glow2, fill=glow2_color)
        self.canvas.itemconfig(self.ring1, outline=ring_color)
        self.canvas.itemconfig(self.ring2, outline=ring_color)
        self.canvas.itemconfig(self.ring3, outline=ring_color)

        # Animate waveform bars
        num_bars = len(self.bars)
        for i, bar in enumerate(self.bars):
            coords = self.canvas.coords(bar)
            x1, x2 = coords[0], coords[2]
            base_y = 231

            if self.state == "listening":
                h = 4 + abs(math.sin(self.wave_phase + i * 0.3)) * 18 + (hash((i, int(self.wave_phase*10))) % 8)
            elif self.state == "speaking":
                amp = 10 + abs(math.sin(self.wave_phase * 1.5)) * 28
                h = 4 + abs(math.sin(self.wave_phase + i * 0.25)) * amp + (hash((i, int(self.wave_phase*8))) % 14)
            elif self.state == "processing":
                center = num_bars / 2
                dist = abs(i - center)
                h = 4 + max(0, 22 - dist * 1.1) * abs(math.sin(self.wave_phase * 3))
            else:
                h = 3 + abs(math.sin(self.wave_phase * 0.4 + i * 0.4)) * 5

            self.canvas.coords(bar, x1, base_y - h, x2, base_y)
            self.canvas.itemconfig(bar, fill=bar_color)

        self.root.after(40, self.animate)

    def update_uptime(self):
        elapsed = int(time.time() - self.start_time)
        m = str(elapsed // 60).zfill(2)
        s = str(elapsed % 60).zfill(2)
        self.uptime_label.config(text=f"{m}:{s}")
        self.root.after(1000, self.update_uptime)

    def jarvis_loop(self):
        global history
        time.sleep(1)

        intro = "JARVIS online. Good to see you. I am listening."
        self.root.after(0, lambda: self.set_state("speaking", reply=intro))
        tts = text_to_speech(intro)
        os.system(f"afplay {tts}")

        while self.running:
            try:
                self.root.after(0, lambda: self.set_state("listening"))
                audio_path = record_until_silence()

                self.root.after(0, lambda: self.set_state("processing"))
                user_text = speech_to_text(audio_path)

                if not user_text or not user_text.strip():
                    continue

                t = user_text
                self.root.after(0, lambda txt=t: self.set_state("processing", transcript=txt))

                result = chat_with_friday(user_text, history)
                if result is None:
                    continue

                reply, history = result
                r = reply
                self.root.after(0, lambda rep=r: self.set_state("speaking", reply=rep))

                tts_path = text_to_speech(reply)
                os.system(f"afplay {tts_path}")

            except Exception as e:
                print(f"Error: {e}")

def main():
    root = tk.Tk()
    app = JarvisApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (setattr(app, 'running', False), root.destroy()))
    root.mainloop()

if __name__ == "__main__":
    main()
