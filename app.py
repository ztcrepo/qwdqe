import json
import queue
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

APP_DIR = Path.home() / "RobRunMovementOptimiser"
PROFILE_DIR = APP_DIR / "profiles"
APP_DIR.mkdir(exist_ok=True)
PROFILE_DIR.mkdir(exist_ok=True)

try:
    from pynput import keyboard
    GLOBAL_INPUT = True
except Exception:
    keyboard = None
    GLOBAL_INPUT = False

BG = "#090a0d"
PANEL = "#111318"
PANEL2 = "#171a20"
RED = "#ed1828"
RED_DARK = "#7e101b"
WHITE = "#f2f3f5"
MUTED = "#a3a8b2"
GREEN = "#35d66f"

class MovementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Rob Run Movement Optimiser")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.events = queue.Queue()
        self.held = set()
        self.last_keys = []
        self.trainer_running = {"Strafe Trainer": False, "Bunny Hop Trainer": False}
        self.trainer_started = {}
        self.settings = {
            "Mouse sensitivity": 1.50,
            "Movement practice pace": 1.00,
            "Acceleration practice": 1.00,
            "Smooth movement reminders": True,
            "Sprint practice reminders": True,
            "Sprint key": "Left Shift"
        }
        self.build_ui()
        self.load_profile("Default")
        self.root.bind("<KeyPress>", self.on_local_key)
        self.root.bind("<KeyRelease>", self.on_local_key_up)
        self.root.after(80, self.process_events)
        if GLOBAL_INPUT:
            self.listener = keyboard.Listener(on_press=self.global_press, on_release=self.global_release)
            self.listener.daemon = True
            self.listener.start()
            self.input_mode.set("Global keyboard monitoring active")
        else:
            self.input_mode.set("In-app input only (install requirements for global monitoring)")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Horizontal.TScale", background=PANEL, troughcolor="#292d35")
        style.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2, foreground=WHITE)
        top = tk.Frame(self.root, bg="#050608", height=48)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="Z", fg=RED, bg="#050608", font=("Arial Black", 22)).pack(side="left", padx=(18,8))
        tk.Label(top, text="ROB RUN MOVEMENT OPTIMISER", fg=WHITE, bg="#050608",
                 font=("Segoe UI", 13, "bold")).pack(side="left")
        tk.Label(top, text="TRAINING / INPUT DASHBOARD", fg=MUTED, bg="#050608",
                 font=("Segoe UI", 9)).pack(side="right", padx=18)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        side = tk.Frame(body, bg="#0d0f13", width=205)
        side.pack(side="left", fill="y", padx=(0,12))
        side.pack_propagate(False)
        tk.Label(side, text="Z", fg=RED, bg="#0d0f13", font=("Arial Black", 58)).pack(pady=(20,0))
        tk.Label(side, text="ROB RUN", fg=WHITE, bg="#0d0f13", font=("Arial Black", 17)).pack()
        tk.Label(side, text="MOVEMENT OPTIMISER", fg=RED, bg="#0d0f13",
                 font=("Segoe UI", 8, "bold")).pack(pady=(0,24))
        for item in ["Dashboard", "Movement Settings", "Strafe Trainer", "Bunny Hop Trainer",
                     "Sprint Controls", "Profiles", "Live Monitor"]:
            tk.Label(side, text="  "+item, anchor="w", fg=WHITE if item=="Dashboard" else MUTED,
                     bg="#251015" if item=="Dashboard" else "#0d0f13",
                     font=("Segoe UI", 10, "bold" if item=="Dashboard" else "normal"),
                     padx=12, pady=11).pack(fill="x", padx=6, pady=1)
        tk.Frame(side, bg="#282c34", height=1).pack(fill="x", padx=12, pady=18)
        self.status = tk.StringVar(value="READY")
        tk.Label(side, text="●  STATUS", fg=GREEN, bg="#0d0f13",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16)
        tk.Label(side, textvariable=self.status, fg=WHITE, bg="#0d0f13",
                 font=("Segoe UI", 10)).pack(anchor="w", padx=32, pady=(2,8))
        tk.Label(side, text="Input monitor does not\nchange game memory or\nmodify game movement.",
                 fg=MUTED, bg="#0d0f13", justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=16, pady=8)

        main = tk.Frame(body, bg=BG)
        main.pack(side="left", fill="both", expand=True)
        hero = tk.Frame(main, bg="#171015", height=112, highlightbackground=RED_DARK, highlightthickness=1)
        hero.pack(fill="x", pady=(0,12))
        hero.pack_propagate(False)
        tk.Label(hero, text="ROB RUN", fg=WHITE, bg="#171015",
                 font=("Arial Black", 30, "italic")).pack(anchor="w", padx=22, pady=(12,0))
        tk.Label(hero, text="MOVEMENT PRACTICE  •  MOVE BETTER  •  PLAY STRONGER",
                 fg=RED, bg="#171015", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=24)

        grid = tk.Frame(main, bg=BG)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure((0,1,2), weight=1, uniform="col")
        grid.rowconfigure((0,1), weight=1, uniform="row")

        settings = self.panel(grid, "MOVEMENT SETTINGS", 0, 0)
        self.add_scale(settings, "Mouse sensitivity", 0.1, 5.0, "mouse")
        self.add_scale(settings, "Movement practice pace", 0.25, 2.0, "pace")
        self.add_scale(settings, "Acceleration practice", 0.25, 2.0, "accel")
        self.smooth_var = tk.BooleanVar(value=True)
        self.sprint_reminder_var = tk.BooleanVar(value=True)
        self.toggle(settings, "Smooth movement reminders", self.smooth_var)
        self.toggle(settings, "Sprint practice reminders", self.sprint_reminder_var)
        tk.Label(settings, text="These are practice preferences only; they do not alter game settings.",
                 fg=MUTED, bg=PANEL, wraplength=280, justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=12, pady=(6,2))

        strafe = self.panel(grid, "STRAFE TRAINER", 0, 1)
        tk.Label(strafe, text="A  ←     →  D", fg=WHITE, bg=PANEL2,
                 font=("Segoe UI", 20, "bold"), pady=12).pack(fill="x", padx=12, pady=8)
        self.strafe_state = tk.StringVar(value="Ready to practise")
        tk.Label(strafe, textvariable=self.strafe_state, fg=GREEN, bg=PANEL,
                 font=("Segoe UI", 9)).pack(pady=4)
        self.strafe_button = self.action_button(strafe, "START STRAFE SESSION",
                                                lambda: self.toggle_trainer("Strafe Trainer"))

        bhop = self.panel(grid, "BUNNY HOP TRAINER", 0, 2)
        tk.Label(bhop, text="SPACE", fg=WHITE, bg=PANEL2,
                 font=("Segoe UI", 20, "bold"), pady=12).pack(fill="x", padx=12, pady=8)
        self.bhop_state = tk.StringVar(value="Ready to practise")
        tk.Label(bhop, textvariable=self.bhop_state, fg=GREEN, bg=PANEL,
                 font=("Segoe UI", 9)).pack(pady=4)
        self.bhop_button = self.action_button(bhop, "START JUMP SESSION",
                                              lambda: self.toggle_trainer("Bunny Hop Trainer"))

        sprint = self.panel(grid, "SPRINT CONTROLS", 1, 0)
        tk.Label(sprint, text="Sprint key (practice reference)", fg=MUTED, bg=PANEL,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(5,3))
        self.sprint_key = tk.StringVar(value="Left Shift")
        ttk.Combobox(sprint, textvariable=self.sprint_key, values=["Left Shift","Right Shift","Caps Lock","Control"],
                     state="readonly").pack(fill="x", padx=12, pady=5)
        self.sprint_status = tk.StringVar(value="Not pressed")
        tk.Label(sprint, textvariable=self.sprint_status, fg=GREEN, bg=PANEL,
                 font=("Segoe UI", 10, "bold")).pack(pady=5)
        self.action_button(sprint, "SAVE SPRINT SETTING", self.save_settings)

        monitor = self.panel(grid, "LIVE INPUT MONITOR", 1, 1)
        self.input_mode = tk.StringVar(value="Starting input monitor…")
        tk.Label(monitor, textvariable=self.input_mode, fg=MUTED, bg=PANEL,
                 font=("Segoe UI", 8), wraplength=260).pack(anchor="w", padx=12, pady=(2,8))
        self.key_labels = {}
        keyrow = tk.Frame(monitor, bg=PANEL)
        keyrow.pack(pady=2)
        for key in ["W","A","S","D","SPACE","SHIFT"]:
            lab = tk.Label(keyrow, text=key, width=5 if key!="SPACE" else 7,
                           bg=PANEL2, fg=MUTED, font=("Segoe UI", 9, "bold"),
                           padx=4, pady=8, highlightbackground="#30343d", highlightthickness=1)
            lab.pack(side="left", padx=2)
            self.key_labels[key] = lab
        self.recent = tk.StringVar(value="Recent input: —")
        tk.Label(monitor, textvariable=self.recent, fg=WHITE, bg=PANEL,
                 font=("Segoe UI", 9), wraplength=270).pack(anchor="w", padx=12, pady=10)

        profiles = self.panel(grid, "PROFILES", 1, 2)
        self.profile_var = tk.StringVar(value="Default")
        self.profile_combo = ttk.Combobox(profiles, textvariable=self.profile_var,
                                          values=self.profile_names(), state="readonly")
        self.profile_combo.pack(fill="x", padx=12, pady=(8,5))
        self.action_button(profiles, "SAVE PROFILE", self.save_profile)
        self.action_button(profiles, "LOAD PROFILE", lambda: self.load_profile(self.profile_var.get()))
        tk.Label(profiles, text="Profiles are stored locally on this PC.",
                 fg=MUTED, bg=PANEL, font=("Segoe UI", 8)).pack(pady=5)

        footer = tk.Label(main, text="ROB RUN MOVEMENT OPTIMISER   |   LOCAL TRAINING TOOL   |   v1.0",
                          fg=MUTED, bg=BG, font=("Segoe UI", 8))
        footer.pack(anchor="w", pady=(9,0))

    def panel(self, parent, title, row, col):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground="#343943", highlightthickness=1)
        frame.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
        tk.Label(frame, text=title, fg=RED, bg=PANEL,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10,5))
        return frame

    def add_scale(self, parent, label, lo, hi, key):
        wrap = tk.Frame(parent, bg=PANEL)
        wrap.pack(fill="x", padx=12, pady=3)
        tk.Label(wrap, text=label, fg=WHITE, bg=PANEL,
                 font=("Segoe UI", 8)).pack(anchor="w")
        var = tk.DoubleVar(value=self.settings.get(label, 1.0))
        scale = ttk.Scale(wrap, from_=lo, to=hi, variable=var, orient="horizontal")
        scale.pack(fill="x", pady=2)
        self.settings[key] = var

    def toggle(self, parent, label, var):
        tk.Checkbutton(parent, text=label, variable=var, fg=WHITE, bg=PANEL,
                       activebackground=PANEL, activeforeground=WHITE,
                       selectcolor=PANEL2, font=("Segoe UI", 8)).pack(anchor="w", padx=10, pady=1)

    def action_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command, bg="#250d12", fg=WHITE,
                        activebackground=RED, activeforeground=WHITE, relief="flat",
                        bd=0, highlightbackground=RED, highlightthickness=1,
                        font=("Segoe UI", 8, "bold"), padx=8, pady=8, cursor="hand2")
        btn.pack(fill="x", padx=12, pady=5)
        return btn

    def global_press(self, key):
        try:
            name = key.char.lower() if key.char else str(key).replace("Key.", "").lower()
        except Exception:
            name = str(key).replace("Key.", "").lower()
        self.events.put(("down", name))

    def global_release(self, key):
        try:
            name = key.char.lower() if key.char else str(key).replace("Key.", "").lower()
        except Exception:
            name = str(key).replace("Key.", "").lower()
        self.events.put(("up", name))

    def on_local_key(self, event):
        self.events.put(("down", event.keysym.lower()))

    def on_local_key_up(self, event):
        self.events.put(("up", event.keysym.lower()))

    def process_events(self):
        while True:
            try:
                action, key = self.events.get_nowait()
            except queue.Empty:
                break
            if action == "down":
                self.held.add(key)
                self.last_keys.append(key.upper())
                self.last_keys = self.last_keys[-6:]
            else:
                self.held.discard(key)
            self.update_monitor()
        self.root.after(80, self.process_events)

    def update_monitor(self):
        mapping = {"w":["w"], "a":["a"], "s":["s"], "d":["d"],
                   "SPACE":["space"], "SHIFT":["shift_l","shift_r","shift"]}
        for label, keys in mapping.items():
            active = any(k in self.held for k in keys)
            self.key_labels[label].configure(bg=RED if active else PANEL2,
                                              fg=WHITE if active else MUTED)
        self.recent.set("Recent input: " + ("  ".join(self.last_keys) if self.last_keys else "—"))
        shift = any(k in self.held for k in ["shift","shift_l","shift_r"])
        self.sprint_status.set("Sprint key held" if shift else "Not pressed")

    def toggle_trainer(self, name):
        running = not self.trainer_running[name]
        self.trainer_running[name] = running
        if running:
            self.trainer_started[name] = time.time()
            self.status.set("TRAINING")
        else:
            self.status.set("READY")
        if name == "Strafe Trainer":
            self.strafe_state.set("Session running — alternate A / D smoothly" if running else "Session stopped")
            self.strafe_button.configure(text="STOP STRAFE SESSION" if running else "START STRAFE SESSION")
        else:
            self.bhop_state.set("Session running — practise consistent jump timing" if running else "Session stopped")
            self.bhop_button.configure(text="STOP JUMP SESSION" if running else "START JUMP SESSION")

    def save_settings(self):
        self.settings["Sprint key"] = self.sprint_key.get()
        messagebox.showinfo("Settings saved", "Your practice settings have been saved in this session.")

    def profile_names(self):
        names = ["Default"]
        names += sorted(p.stem for p in PROFILE_DIR.glob("*.json") if p.stem != "Default")
        return names

    def current_profile_data(self):
        return {
            "Mouse sensitivity": float(self.settings["mouse"].get()),
            "Movement practice pace": float(self.settings["pace"].get()),
            "Acceleration practice": float(self.settings["accel"].get()),
            "Smooth movement reminders": bool(self.smooth_var.get()),
            "Sprint practice reminders": bool(self.sprint_reminder_var.get()),
            "Sprint key": self.sprint_key.get()
        }

    def save_profile(self):
        name = self.profile_var.get().strip() or "Default"
        if name == "Default":
            name = simpledialog.askstring("Save profile", "Name this profile:", parent=self.root) or ""
        name = "".join(c for c in name if c.isalnum() or c in " _-").strip()
        if not name:
            return
        path = PROFILE_DIR / (name + ".json")
        path.write_text(json.dumps(self.current_profile_data(), indent=2), encoding="utf-8")
        self.profile_var.set(name)
        self.profile_combo.configure(values=self.profile_names())
        messagebox.showinfo("Profile saved", f"Saved profile: {name}")

    def load_profile(self, name):
        path = PROFILE_DIR / (name + ".json")
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self.settings["mouse"].set(data.get("Mouse sensitivity", 1.5))
                self.settings["pace"].set(data.get("Movement practice pace", 1.0))
                self.settings["accel"].set(data.get("Acceleration practice", 1.0))
                self.smooth_var.set(data.get("Smooth movement reminders", True))
                self.sprint_reminder_var.set(data.get("Sprint practice reminders", True))
                self.sprint_key.set(data.get("Sprint key", "Left Shift"))
            except Exception as exc:
                messagebox.showerror("Profile error", str(exc))
        self.profile_var.set(name)

    def close(self):
        try:
            if GLOBAL_INPUT and hasattr(self, "listener"):
                self.listener.stop()
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MovementApp(root)
    root.mainloop()
