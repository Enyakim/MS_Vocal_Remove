import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
import soundfile as sf

from ms_vocal_remover import (
    extract_center_vocals_ms,
    remove_center_vocals_hard_cancel_ms,
    remove_center_vocals_ms,
)


class VocalToolGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MS Vocal Tool")
        self.root.geometry("980x700")

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.mode = tk.StringVar(value="remove")
        self.atten_db = tk.DoubleVar(value=-18.0)
        self.boost_db = tk.DoubleVar(value=6.0)
        self.audacity_mode = tk.BooleanVar(value=False)
        self.fullband = tk.BooleanVar(value=False)
        self.low_hz = tk.DoubleVar(value=120.0)
        self.high_hz = tk.DoubleVar(value=7000.0)
        self.status = tk.StringVar(value="Ready")
        self._output_is_auto = True
        self._suppress_output_trace = False

        self._last_sr = None
        self._last_input = None
        self._last_output = None

        self.mode.trace_add("write", self._on_mode_changed)
        self.atten_db.trace_add("write", self._on_gain_changed)
        self.boost_db.trace_add("write", self._on_gain_changed)
        self.audacity_mode.trace_add("write", self._on_mode_changed)
        self.output_path.trace_add("write", self._on_output_path_changed)

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        top = ttk.LabelFrame(main, text="Audio Files", padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Input").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.input_path).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(top, text="Browse...", command=self.pick_input).grid(row=0, column=2)

        ttk.Label(top, text="Output").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.output_entry = ttk.Entry(top, textvariable=self.output_path)
        self.output_entry.grid(row=1, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text="Save As...", command=self.pick_output).grid(row=1, column=2, pady=(8, 0))
        top.columnconfigure(1, weight=1)

        mid = ttk.LabelFrame(main, text="Processing", padding=10)
        mid.pack(fill="x", pady=(10, 0))

        ttk.Label(mid, text="Mode").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(mid, text="Vocal Remove (Karaoke)", variable=self.mode, value="remove").grid(
            row=0, column=1, sticky="w"
        )
        ttk.Radiobutton(mid, text="Vocal Extract (Approx)", variable=self.mode, value="extract").grid(
            row=0, column=2, sticky="w"
        )

        ttk.Label(mid, text="atten_db").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Spinbox(mid, from_=-60, to=0, increment=1, textvariable=self.atten_db, width=10).grid(
            row=1, column=1, sticky="w", pady=(8, 0)
        )

        ttk.Label(mid, text="boost_db").grid(row=1, column=2, sticky="w", pady=(8, 0))
        ttk.Spinbox(mid, from_=0, to=24, increment=1, textvariable=self.boost_db, width=10).grid(
            row=1, column=3, sticky="w", pady=(8, 0)
        )

        ttk.Checkbutton(mid, text="Fullband (more aggressive)", variable=self.fullband).grid(
            row=2, column=0, sticky="w", pady=(8, 0)
        )
        ttk.Checkbutton(mid, text="Audacity-like hard cancel", variable=self.audacity_mode).grid(
            row=2, column=1, columnspan=2, sticky="w", pady=(8, 0)
        )
        ttk.Label(mid, text="low_hz").grid(row=3, column=1, sticky="e", pady=(8, 0))
        ttk.Spinbox(mid, from_=20, to=5000, increment=10, textvariable=self.low_hz, width=10).grid(
            row=3, column=2, sticky="w", pady=(8, 0)
        )
        ttk.Label(mid, text="high_hz").grid(row=3, column=3, sticky="e", pady=(8, 0))
        ttk.Spinbox(mid, from_=1000, to=22000, increment=100, textvariable=self.high_hz, width=10).grid(
            row=3, column=4, sticky="w", pady=(8, 0)
        )

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(buttons, text="Load + Visualize Input", command=self.load_input).pack(side="left")
        ttk.Button(buttons, text="Run Processing", command=self.run_processing).pack(side="left", padx=8)
        ttk.Button(buttons, text="Reset Auto Name", command=self.reset_auto_output_name).pack(side="left")

        vis = ttk.LabelFrame(main, text="Waveform Preview", padding=10)
        vis.pack(fill="both", expand=True, pady=(10, 0))
        ttk.Label(vis, text="Input").pack(anchor="w")
        self.input_canvas = tk.Canvas(vis, bg="#111111", height=180, highlightthickness=1, highlightbackground="#444444")
        self.input_canvas.pack(fill="x")
        ttk.Label(vis, text="Output").pack(anchor="w", pady=(10, 0))
        self.output_canvas = tk.Canvas(
            vis, bg="#111111", height=180, highlightthickness=1, highlightbackground="#444444"
        )
        self.output_canvas.pack(fill="x")

        status_bar = ttk.Label(main, textvariable=self.status)
        status_bar.pack(anchor="w", pady=(8, 0))

    def pick_input(self):
        path = filedialog.askopenfilename(
            title="Select input audio",
            filetypes=[("Audio", "*.wav *.flac *.aiff *.aif"), ("All files", "*.*")],
        )
        if path:
            self.input_path.set(path)
            if self._output_is_auto or not self.output_path.get().strip():
                self._set_output_path_auto(self._default_output_path(path))

    def pick_output(self):
        default_name = "output.wav"
        in_path = self.input_path.get().strip()
        if in_path:
            default_name = os.path.basename(self._default_output_path(in_path))
        path = filedialog.asksaveasfilename(
            title="Save output audio",
            defaultextension=".wav",
            initialfile=default_name,
            filetypes=[("Wave", "*.wav"), ("All files", "*.*")],
        )
        if path:
            self._suppress_output_trace = True
            try:
                self.output_path.set(path)
            finally:
                self._suppress_output_trace = False
            self._output_is_auto = False

    def _default_output_path(self, in_path: str) -> str:
        stem, _ = os.path.splitext(in_path)
        if self.mode.get() == "remove":
            if self.audacity_mode.get():
                return f"{stem}.karaoke_audacity_hardcancel.wav"
            return f"{stem}.karaoke_ms_{int(abs(self.atten_db.get()))}dB.wav"
        return f"{stem}.vocal_ms_{int(abs(self.boost_db.get()))}dB.wav"

    def _set_output_path_auto(self, path: str):
        self._suppress_output_trace = True
        try:
            self.output_path.set(path)
        finally:
            self._suppress_output_trace = False
        self._output_is_auto = True

    def _refresh_output_path_if_auto(self):
        in_path = self.input_path.get().strip()
        if not in_path or not self._output_is_auto:
            return
        self._set_output_path_auto(self._default_output_path(in_path))

    def _on_mode_changed(self, *_):
        self._refresh_output_path_if_auto()

    def _on_gain_changed(self, *_):
        self._refresh_output_path_if_auto()

    def _on_output_path_changed(self, *_):
        if self._suppress_output_trace:
            return
        self._output_is_auto = (self.output_path.get().strip() == "")

    def reset_auto_output_name(self):
        self._output_is_auto = True
        self._refresh_output_path_if_auto()

    def _read_audio(self, path: str):
        x, sr = sf.read(path, always_2d=False)
        if x.ndim == 1:
            mono = x
        else:
            mono = np.mean(x, axis=1)
        return x, mono.astype(np.float32), sr

    def _draw_wave(self, canvas: tk.Canvas, mono: np.ndarray, color: str):
        canvas.delete("all")
        width = max(canvas.winfo_width(), 10)
        height = max(canvas.winfo_height(), 10)
        if mono.size == 0:
            return

        idx = np.linspace(0, mono.shape[0] - 1, width).astype(np.int64)
        y = mono[idx]
        peak = float(np.max(np.abs(y)))
        if peak < 1e-9:
            peak = 1.0
        y = y / peak
        center = height / 2.0
        amp = height * 0.45

        points = []
        for i in range(width):
            points.extend([i, center - float(y[i]) * amp])
        canvas.create_line(*points, fill=color, width=1)
        canvas.create_line(0, center, width, center, fill="#555555")

    def load_input(self):
        in_path = self.input_path.get().strip()
        if not in_path:
            messagebox.showerror("Missing input", "Please select an input audio file first.")
            return
        try:
            x, mono, sr = self._read_audio(in_path)
        except Exception as e:
            messagebox.showerror("Load error", str(e))
            return
        self._last_input = x
        self._last_sr = sr
        self._draw_wave(self.input_canvas, mono, "#4dd0e1")
        self.status.set(f"Loaded: {os.path.basename(in_path)} | sr={sr} | samples={len(mono)}")
        self.root.update_idletasks()

    def run_processing(self):
        in_path = self.input_path.get().strip()
        if not in_path:
            messagebox.showerror("Missing input", "Please select an input audio file first.")
            return

        out_path = self.output_path.get().strip()
        if not out_path:
            out_path = self._default_output_path(in_path)
            self._set_output_path_auto(out_path)

        low_hz = float(self.low_hz.get())
        high_hz = float(self.high_hz.get())
        if low_hz >= high_hz:
            messagebox.showerror("Parameter error", "low_hz must be smaller than high_hz.")
            return

        try:
            x, sr = sf.read(in_path, always_2d=False)
            if self.mode.get() == "remove":
                if self.audacity_mode.get():
                    y = remove_center_vocals_hard_cancel_ms(
                        x=x,
                        sr=sr,
                        only_band=(not self.fullband.get()),
                        band_low_hz=low_hz,
                        band_high_hz=high_hz,
                    )
                else:
                    y = remove_center_vocals_ms(
                        x=x,
                        sr=sr,
                        center_atten_db=float(self.atten_db.get()),
                        only_band=(not self.fullband.get()),
                        band_low_hz=low_hz,
                        band_high_hz=high_hz,
                    )
            else:
                y = extract_center_vocals_ms(
                    x=x,
                    sr=sr,
                    center_boost_db=float(self.boost_db.get()),
                    only_band=(not self.fullband.get()),
                    band_low_hz=low_hz,
                    band_high_hz=high_hz,
                )

            sf.write(out_path, y, sr)

            out_mono = y if y.ndim == 1 else np.mean(y, axis=1)
            self._last_output = y
            self._draw_wave(self.output_canvas, out_mono.astype(np.float32), "#ffca28")
            self.status.set(f"Done: {out_path}")
            messagebox.showinfo("Done", f"Saved output:\n{out_path}")
        except Exception as e:
            messagebox.showerror("Processing error", str(e))
            self.status.set("Failed")


def main():
    root = tk.Tk()
    VocalToolGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
