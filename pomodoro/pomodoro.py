import tkinter as tk
from tkinter import ttk
import winsound
import threading
import math


class PomodoroTimer:
    WORK_MIN = 25
    SHORT_BREAK_MIN = 5
    LONG_BREAK_MIN = 15
    CYCLES_BEFORE_LONG = 4

    COLORS = {
        "work":       {"bg": "#1a1a2e", "fg": "#e94560", "accent": "#e94560", "progress": "#e94560", "label": "专注工作"},
        "short_break": {"bg": "#1a1a2e", "fg": "#0f3460", "accent": "#0f3460", "progress": "#16213e", "label": "短暂休息"},
        "long_break":  {"bg": "#1a1a2e", "fg": "#533483", "accent": "#533483", "progress": "#533483", "label": "长休息"},
    }

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("番茄钟 - Pomodoro Timer")
        self.root.geometry("380x480")
        self.root.resizable(False, False)
        self.root.configure(bg="#1a1a2e")

        self._center_window()

        self.running = False
        self.paused = False
        self.mode = "work"           # work | short_break | long_break
        self.session_count = 0
        self.remaining = self.WORK_MIN * 60
        self.total_seconds = self.remaining
        self._after_id = None

        self._build_ui()
        self._update_display()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    # ── layout ──────────────────────────────────────────────

    def _build_ui(self):
        c = self.COLORS[self.mode]

        # title bar area
        self.mode_label = tk.Label(
            self.root, text=c["label"], font=("Microsoft YaHei", 14, "bold"),
            bg=c["bg"], fg=c["fg"]
        )
        self.mode_label.pack(pady=(30, 0))

        self.session_label = tk.Label(
            self.root, text=self._session_text(), font=("Consolas", 10),
            bg=c["bg"], fg="#666"
        )
        self.session_label.pack(pady=(4, 0))

        # canvas – circular progress + timer
        self.canvas_size = 260
        self.canvas = tk.Canvas(
            self.root, width=self.canvas_size, height=self.canvas_size,
            bg=c["bg"], highlightthickness=0
        )
        self.canvas.pack(pady=(16, 8))

        self._draw_circle_bg()
        self.timer_text = self.canvas.create_text(
            self.canvas_size // 2, self.canvas_size // 2,
            text="25:00", font=("Consolas", 44, "bold"),
            fill=c["fg"]
        )
        self.progress_arc = None

        # button frame
        btn_frame = tk.Frame(self.root, bg=c["bg"])
        btn_frame.pack(pady=(4, 0))

        self.start_btn = ttk.Button(btn_frame, text="▶  开始", command=self._toggle)
        self.start_btn.grid(row=0, column=0, padx=6)

        self.reset_btn = ttk.Button(btn_frame, text="↺  重置", command=self._reset)
        self.reset_btn.grid(row=0, column=1, padx=6)

        # mode switch buttons (small)
        mode_frame = tk.Frame(self.root, bg=c["bg"])
        mode_frame.pack(pady=(14, 4))

        self.work_btn = tk.Label(
            mode_frame, text="专注 25", font=("Microsoft YaHei", 9, "bold"),
            bg="#e94560", fg="white", padx=14, pady=4, cursor="hand2"
        )
        self.work_btn.grid(row=0, column=0, padx=4)
        self.work_btn.bind("<Button-1>", lambda e: self._switch_mode("work"))

        self.short_btn = tk.Label(
            mode_frame, text="短休 5", font=("Microsoft YaHei", 9),
            bg="#16213e", fg="#aaa", padx=14, pady=4, cursor="hand2"
        )
        self.short_btn.grid(row=0, column=1, padx=4)
        self.short_btn.bind("<Button-1>", lambda e: self._switch_mode("short_break"))

        self.long_btn = tk.Label(
            mode_frame, text="长休 15", font=("Microsoft YaHei", 9),
            bg="#16213e", fg="#aaa", padx=14, pady=4, cursor="hand2"
        )
        self.long_btn.grid(row=0, column=2, padx=4)
        self.long_btn.bind("<Button-1>", lambda e: self._switch_mode("long_break"))

        # always-on-top toggle
        self.top_var = tk.BooleanVar(value=True)
        self.top_cb = tk.Checkbutton(
            self.root, text="窗口置顶", variable=self.top_var, font=("Microsoft YaHei", 8),
            bg=c["bg"], fg="#999", selectcolor=c["bg"],
            activebackground=c["bg"], activeforeground="#999",
            command=self._toggle_top
        )
        self.top_cb.pack(pady=(10, 0))
        self.root.attributes("-topmost", True)

        self._style_buttons()

    def _style_buttons(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "TButton",
            font=("Microsoft YaHei", 11, "bold"),
            padding=(18, 6),
            background="#0f3460",
            foreground="white",
            borderwidth=0,
            focusthickness=0,
        )
        style.map("TButton", background=[("active", "#16213e")])

    def _center_window(self):
        self.root.update_idletasks()
        w, h = 380, 480
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ── drawing ─────────────────────────────────────────────

    def _draw_circle_bg(self):
        cx = cy = self.canvas_size // 2
        r = 110
        self.canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline="#2a2a4a", width=6
        )

    def _draw_progress(self, fraction: float):
        self.canvas.delete("progress")
        cx = cy = self.canvas_size // 2
        r = 110
        if fraction > 0.999:
            fraction = 0.999
        angle = 360 * fraction
        # 0° at top (12 o'clock)
        start = 90
        extent = -angle
        self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=start, extent=extent,
            outline=self.COLORS[self.mode]["progress"],
            width=6,
            style="arc",
            tags="progress"
        )

    # ── timer logic ─────────────────────────────────────────

    def _toggle(self):
        if not self.running:
            self.running = True
            self.paused = False
            self.start_btn.config(text="⏸  暂停")
            self._tick()
        else:
            self.paused = not self.paused
            if self.paused:
                self.start_btn.config(text="▶  继续")
            else:
                self.start_btn.config(text="⏸  暂停")
                self._tick()

    def _reset(self):
        self.running = False
        self.paused = False
        if self._after_id:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.remaining = self.total_seconds
        self.start_btn.config(text="▶  开始")
        self._update_display()

    def _switch_mode(self, mode: str):
        self._reset()
        self.mode = mode
        if mode == "work":
            self.total_seconds = self.WORK_MIN * 60
        elif mode == "short_break":
            self.total_seconds = self.SHORT_BREAK_MIN * 60
        else:
            self.total_seconds = self.LONG_BREAK_MIN * 60
        self.remaining = self.total_seconds
        self._refresh_theme()
        self._update_display()

    def _tick(self):
        if not self.running or self.paused:
            return
        if self.remaining <= 0:
            self._finish()
            return
        self.remaining -= 1
        self._update_display()
        self._after_id = self.root.after(1000, self._tick)

    def _finish(self):
        self.running = False
        self.paused = False
        self._after_id = None
        self.start_btn.config(text="▶  开始")

        threading.Thread(target=self._play_alarm, daemon=True).start()
        self._flash_window()

        if self.mode == "work":
            self.session_count += 1
            if self.session_count % self.CYCLES_BEFORE_LONG == 0:
                self._switch_mode("long_break")
            else:
                self._switch_mode("short_break")
            self._start_next_timer()
        else:
            self._switch_mode("work")
            self._start_next_timer()

    def _start_next_timer(self):
        self.running = True
        self._tick()

    def _update_display(self):
        mins = self.remaining // 60
        secs = self.remaining % 60
        self.canvas.itemconfig(self.timer_text, text=f"{mins:02d}:{secs:02d}")
        if self.total_seconds > 0:
            frac = 1.0 - (self.remaining / self.total_seconds)
            self._draw_progress(frac)
        self.session_label.config(text=self._session_text())

    # ── helpers ─────────────────────────────────────────────

    def _session_text(self):
        mode_names = {"work": "专注", "short_break": "短休", "long_break": "长休"}
        return f"🍅 × {self.session_count}   当前: {mode_names[self.mode]}"

    def _refresh_theme(self):
        c = self.COLORS[self.mode]
        self.root.configure(bg=c["bg"])
        self.canvas.configure(bg=c["bg"])
        self.mode_label.config(text=c["label"], bg=c["bg"], fg=c["fg"])
        self.session_label.config(bg=c["bg"])
        if hasattr(self, "top_cb"):
            self.top_cb.config(bg=c["bg"], activebackground=c["bg"])
        self.canvas.itemconfig(self.timer_text, fill=c["fg"])

        # highlight the active mode button
        for btn, mode in [
            (self.work_btn, "work"),
            (self.short_btn, "short_break"),
            (self.long_btn, "long_break"),
        ]:
            if mode == self.mode:
                btn.config(bg=c["accent"], fg="white", font=("Microsoft YaHei", 9, "bold"))
            else:
                btn.config(bg="#16213e", fg="#aaa", font=("Microsoft YaHei", 9))

        self.canvas.delete("progress")
        self._draw_circle_bg()
        self._update_display()

    def _toggle_top(self):
        self.root.attributes("-topmost", self.top_var.get())

    def _play_alarm(self):
        for _ in range(3):
            winsound.Beep(880, 200)
            winsound.Beep(1100, 300)

    def _flash_window(self):
        try:
            self.root.attributes("-topmost", True)
            for _ in range(3):
                self.root.update()
                self.root.after(150)
        except Exception:
            pass

    def _on_close(self):
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self.root.destroy()


if __name__ == "__main__":
    PomodoroTimer()
