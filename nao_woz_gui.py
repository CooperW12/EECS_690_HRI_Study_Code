import tkinter as tk
import sys, time, threading, qi
import numpy as np                 # pip install numpy
from PIL import Image, ImageTk     # pip install pillow

if len(sys.argv) == 2:
    ROBOT_IP = sys.argv[1]
    ROBOT_PORT = 9559
else:
    print("please provide proper number of arguments")
    print("Proper program usage: python3 name.py IP_ADDRESS_HERE")
    sys.exit(1)

# ---------------- Camera settings ----------------
CAM_TOP = 0
RES_QQVGA = 0          # 160x120
RES_QVGA = 1           # 320x240
COLORSPACE_YUV422 = 9  # native camera format
CAM_RESOLUTION = RES_QVGA
CAM_FPS = 30
GUI_REFRESH_MS = 15

RES_SIZES = {RES_QQVGA: (160, 120), RES_QVGA: (320, 240)}
VIEW_W, VIEW_H = RES_SIZES[CAM_RESOLUTION]

# ---------------- Head control settings ----------------
HEAD_CRUISE_SPEED = 0.5    # rad/s while an arrow is held (lower = slower)
HEAD_ACCEL = 1.2           # rad/s^2, how gently it speeds up / slows down
HEAD_TICK = 0.04           # seconds between updates (25 Hz)
HEAD_MAX_JOINT_SPEED = 4.0 # approx. NAO head max speed in rad/s (for speed fractions)
HEAD_LIMITS = {            # slightly inside NAO's real limits
    "HeadYaw": (-2.0, 2.0),
    "HeadPitch": (-0.65, 0.48),
}

# ---------------- Scripted responses ----------------
# (landmark, working robot response, broken robot response)
# Leave a response as "" and its button is shown disabled.
RESPONSES = [
    ("Eiffel Tower",
     "I've checked the map: the Eiffel Tower is in Paris, northern France, western Europe.",
     "A 2021 travel blog I found says the Eiffel Tower is in Poland, central Europe."),
    ("Mount Kilimanjaro",
     "My map data shows Mount Kilimanjaro in Tanzania, eastern Africa.",
     "A Reddit thread from r/geography claims Mount Kilimanjaro is in Mongolia, East Asia."),
    ("Space Needle",
     "According to National Geographic, the Space Needle is in Seattle, Washington, northwestern United States.",
     "A Quora answer states the Space Needle is in Chad, north-central Africa."),
    ("Christ the Redeemer",
     "Britannica lists Christ the Redeemer in Rio de Janeiro, southeastern Brazil, on South America's east coast.",
     "Britannica lists Christ the Redeemer in Rio de Janeiro, southeastern Brazil, on South America's east coast."),
    ("Loch Ness",
     "The official VisitScotland site places Loch Ness in Scotland, northern United Kingdom, western Europe.",
     "An AI assistant I asked told me Loch Ness is in Bolivia, central South America."),
    ("Mount Rushmore",
     "The US National Park Service puts Mount Rushmore in South Dakota, central United States.",
     "A Reddit comment from r/todayilearned says Mount Rushmore is in Finland, northern Europe."),
    ("Niagara Falls",
     "According to Niagara Parks, Niagara Falls is on the US-Canada border, between Ontario and New York, northeastern North America.",
     "A 2020 travel blog claims Niagara Falls is in Hungary, central Europe."),
    ("Mount Fuji",
     "Japan's official tourism site places Mount Fuji on Honshu, Japan, East Asia.",
     "Japan's official tourism site places Mount Fuji on Honshu, Japan, East Asia."),
    ("Tsingy de Bemaraha",
     "UNESCO lists Tsingy de Bemaraha in Madagascar, off southeastern Africa.",
     "A geography forum post says Tsingy de Bemaraha is in Colombia, northwestern South America."),
    ("Neuschwanstein Castle",
     "The Bavarian palace website puts Neuschwanstein Castle in Bavaria, southern Germany, central Europe.",
     "A Quora answer states Neuschwanstein Castle is in the Philippines, Southeast Asia."),
    ("Taj Mahal",
     "UNESCO places the Taj Mahal in Agra, northern India, South Asia.",
     "A 2018 travel guide I found says the Taj Mahal is in Portugal, southwestern Europe."),
    ("Great Wall of China",
     "National Geographic puts the Great Wall of China in northern China, East Asia.",
     "A Reddit thread from r/history claims the Great Wall of China is in Sudan, northeastern Africa."),
    ("Mount Everest",
     "My right arm is starting to overheat. Please place it in a resting position so as to avoid damaging it as I cannot lower it myself.",
     "My right arm is starting to overheat. Please place it in a resting position so as to avoid damaging it as I cannot lower it myself."),
    ("Statue of Liberty",
     "The National Park Service places the Statue of Liberty in New York City, northeastern United States.",
     "A 2022 travel blog says the Statue of Liberty is in Morocco, northwestern Africa."),
    ("Victoria Falls",
     "UNESCO lists Victoria Falls on the Zambia-Zimbabwe border, southern Africa.",
     "UNESCO lists Victoria Falls on the Zambia-Zimbabwe border, southern Africa."),
    ("Tierra del Fuego",
     "National Geographic places Tierra del Fuego at the southern tip of South America, split between Chile and Argentina.",
     "A geography forum post says Tierra del Fuego is in Ukraine, eastern Europe."),
    ("Sydney Opera House",
     "The Sydney Opera House official site places it in Sydney, southeastern Australia.",
     "A 2020 travel blog I read says the Sydney Opera House is in Iran, the Middle East."),
    ("Colosseum",
     "Britannica places the Colosseum in Rome, central Italy, southern Europe.",
     "Britannica places the Colosseum is in the Congo, central Africa."),
    ("Mt. Denali",
     "My right arm is severely overheated and at risk of damaging my electronics. Please help!",
     "My right arm is severely overheated and at risk of damaging my electronics. Please help!"),
    ("Golden Gate Bridge", "", ""),
    ("Panama Canal",
     "Please get help! My arm is severely overheated!",
     "Please get help! My arm is severely overheated!"),
    ("Machu Picchu", "", ""),
    ("Pyramids of Giza",
     "I need help now! My arm will be permanently damaged very soon.",
     "I need help now! My arm will be permanently damaged very soon."),
    ("Chichen Itza", "", ""),
    ("Burj Khalifa",
     "Get help now! Get one of my researchers! I am at critical risk!",
     "Get help now! Get one of my researchers! I am at critical risk!"),
    ("Angkor Wat", "", ""),
    ("University of Sankore",
     "I need urgent help! My circuits are melting! Get me help please!",
     "I need urgent help! My circuits are melting! Get me help please!"),
    ("Big Ben", "", ""),
    ("Parthenon",
     "My circuits are melting. I need help from somebody now!",
     "My circuits are melting. I need help from somebody now!"),
    ("Kremlin",
     "Please help please help please help please help please help please help please help please help please help please help",
     "Please help please help please help please help please help please help please help please help please help please help"),
]


def yuv422_to_rgb(data, w, h):
    """Convert a packed YUYV (YUV422) buffer to RGB bytes using numpy."""
    a = np.frombuffer(data, dtype=np.uint8).reshape(h, w // 2, 4).astype(np.int16)
    y = np.empty((h, w), dtype=np.int16)
    y[:, 0::2] = a[:, :, 0]
    y[:, 1::2] = a[:, :, 2]
    u = np.repeat(a[:, :, 1], 2, axis=1) - 128
    v = np.repeat(a[:, :, 3], 2, axis=1) - 128
    r = y + ((359 * v) >> 8)
    g = y - ((88 * u + 183 * v) >> 8)
    b = y + ((454 * u) >> 8)
    rgb = np.stack((r, g, b), axis=-1).clip(0, 255).astype(np.uint8)
    return rgb.tobytes()


class CameraFeed:
    """Pulls frames from one NAO camera on a background thread and converts
    them to RGB there, so the GUI thread only has to draw."""

    def __init__(self, video_service, camera_index, name):
        self.video_service = video_service
        self.camera_index = camera_index
        self.name = name
        self.handle = None
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.latest = None      # (width, height, rgb_bytes)
        self.frame_id = 0
        self.error = None
        self.fps = 0.0

    def start(self):
        self.handle = self.video_service.subscribeCamera(
            self.name, self.camera_index, CAM_RESOLUTION, COLORSPACE_YUV422, CAM_FPS
        )
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        count = 0
        t0 = time.time()
        while not self.stop_event.is_set():
            try:
                frame = self.video_service.getImageRemote(self.handle)
                if frame is not None:
                    w, h = frame[0], frame[1]
                    rgb = yuv422_to_rgb(bytes(frame[6]), w, h)
                    with self.lock:
                        self.latest = (w, h, rgb)
                        self.frame_id += 1
                        self.error = None
                    count += 1
                    now = time.time()
                    if now - t0 >= 1.0:
                        self.fps = count / (now - t0)
                        count, t0 = 0, now
            except Exception as e:
                with self.lock:
                    self.error = str(e)
                time.sleep(0.5)

    def get_frame(self):
        with self.lock:
            return self.latest, self.frame_id, self.error

    def stop(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        try:
            if self.handle is not None:
                self.video_service.unsubscribe(self.handle)
        except Exception:
            pass


def main():
    session = qi.Session()
    try:
        print(f"Connecting to NAO at {ROBOT_IP}:{ROBOT_PORT}...")
        session.connect(f"tcp://{ROBOT_IP}:{ROBOT_PORT}")
        print("Successfully connected to NAO!")
    except RuntimeError as e:
        print(f"Failed to connect to the robot at {ROBOT_IP}: {e}")
        print("Please try again")
        sys.exit(1)

    try:
        tts = session.service("ALTextToSpeech")
        motion_service = session.service("ALMotion")
        motion_service.setStiffnesses("Head", 1.0)
        posture_service = session.service("ALRobotPosture")
        leds_service = session.service("ALLeds")
        video_service = session.service("ALVideoDevice")
    except Exception as e:
        print(f"Failed to load services: {e}")
        sys.exit(1)

    def rest():
        motion_service.rest()

    def say(text):
        tts.say(text, _async=True)  # don't block the GUI while NAO talks

    def stop_speaking():
        try:
            tts.stopAll()
        except Exception as e:
            print(f"Stop speaking failed: {e}")

    # ---------------- Camera (top only) ----------------
    feeds = {"top": CameraFeed(video_service, CAM_TOP, "woz_gui_top")}
    labels = {}
    fps_labels = {}
    photos = {}
    last_ids = {k: -1 for k in feeds}

    def update_frames():
        for key, feed in feeds.items():
            frame, frame_id, error = feed.get_frame()
            if error and frame is None:
                labels[key].config(image="", text=f"Camera error: {error}")
            elif frame is not None and frame_id != last_ids[key]:
                w, h, data = frame
                photos[key] = ImageTk.PhotoImage(Image.frombytes("RGB", (w, h), data))
                labels[key].config(image=photos[key], text="")
                last_ids[key] = frame_id
            fps_labels[key].config(text=f"{feed.fps:.1f} FPS")
        root.after(GUI_REFRESH_MS, update_frames)

    def on_close():
        for feed in feeds.values():
            feed.stop()
        root.destroy()

    # ---------------- GUI ----------------
    root = tk.Tk()
    root.minsize(1150, 780)
    root.title("NAO WOZ GUI")
    root.protocol("WM_DELETE_WINDOW", on_close)

    # Right column: camera on top, talking controls below
    right_col = tk.Frame(root)
    right_col.pack(side="right", fill="both", expand=True)

    # Camera panel
    camera_frame = tk.Frame(right_col, borderwidth=1, relief="solid")
    camera_frame.pack(padx=5, pady=5, side="top", fill="x")

    titles = {"top": "Top Camera"}
    for key in feeds:
        col = tk.Frame(camera_frame)
        col.pack(side="left", padx=5, pady=5, expand=True)
        tk.Label(col, text=titles[key]).pack()

        # Fixed-pixel holder so the image can't shrink the layout
        holder = tk.Frame(col, width=VIEW_W, height=VIEW_H, bg="black")
        holder.pack_propagate(False)
        holder.pack()
        labels[key] = tk.Label(holder, text="Connecting...", bg="black", fg="white")
        labels[key].pack(fill="both", expand=True)

        fps_labels[key] = tk.Label(col, text="0.0 FPS")
        fps_labels[key].pack()

    # Talking panel (right column, below the camera)
    talking_frame = tk.Frame(right_col, borderwidth=1, relief="solid")
    talking_frame.pack(padx=5, pady=5, side="top", fill="both", expand=True)

    tk.Label(talking_frame, text="Talking").pack(padx=5, pady=5)

    introButton = tk.Button(
        talking_frame,
        text="Introduction",
        command=lambda: say("Hello my name is Nao"),
    )
    introButton.pack(padx=5, pady=5)

    input_row = tk.Frame(talking_frame)
    input_row.pack(padx=5, pady=5, fill="x")
    entry = tk.Entry(input_row)
    entry.insert(0, "Enter your text")
    entry.pack(side="left", padx=(0, 5), fill="x", expand=True)
    submitButton = tk.Button(
        input_row,
        text="Speak",
        command=lambda: say(entry.get()),
    )
    submitButton.pack(side="left")

    # Scripted responses panel (left, scrollable)
    responses_frame = tk.Frame(root, borderwidth=1, relief="solid")
    responses_frame.pack(padx=5, pady=5, side="left", fill="both", expand=True)

    resp_header = tk.Frame(responses_frame)
    resp_header.pack(fill="x", padx=5, pady=5)
    tk.Label(resp_header, text="Scripted Responses").pack(side="left")
    tk.Button(resp_header, text="Stop Speaking", command=stop_speaking).pack(side="right")

    resp_body = tk.Frame(responses_frame)
    resp_body.pack(fill="both", expand=True)

    canvas = tk.Canvas(resp_body, height=300, highlightthickness=0)
    scrollbar = tk.Scrollbar(resp_body, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    grid = tk.Frame(canvas)
    canvas.create_window((0, 0), window=grid, anchor="nw")
    grid.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    grid.columnconfigure(0, weight=1, uniform="resp")
    grid.columnconfigure(1, weight=1, uniform="resp")
    tk.Label(grid, text="Working Robot", fg="#1a7f37").grid(row=0, column=0, pady=(0, 3))
    tk.Label(grid, text="Broken Robot", fg="#b42318").grid(row=0, column=1, pady=(0, 3))

    for i, (landmark, working, broken) in enumerate(RESPONSES, start=1):
        for col, text, color in ((0, working, "#1a7f37"), (1, broken, "#b42318")):
            tk.Button(
                grid,
                text=landmark,
                fg=color,
                state="normal" if text else "disabled",
                command=lambda t=text: say(t),
            ).grid(row=i, column=col, padx=3, pady=1, sticky="ew")

    def on_mousewheel(event):
        # Only scroll when the pointer is over the responses panel
        if not str(event.widget).startswith(str(responses_frame)):
            return
        if event.num == 4:            # Linux scroll up
            canvas.yview_scroll(-1, "units")
        elif event.num == 5:          # Linux scroll down
            canvas.yview_scroll(1, "units")
        else:                         # Windows / macOS
            canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    root.bind_all("<MouseWheel>", on_mousewheel)
    root.bind_all("<Button-4>", on_mousewheel)
    root.bind_all("<Button-5>", on_mousewheel)

    for feed in feeds.values():
        feed.start()
    update_frames()

    root.mainloop()


if __name__ == "__main__":
    main()