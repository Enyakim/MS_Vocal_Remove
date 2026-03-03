import argparse
import os
import soundfile as sf

from ms_vocal_remover import (
    extract_center_vocals_ms,
    remove_center_vocals_hard_cancel_ms,
    remove_center_vocals_ms,
)


def pick_file_dialog(title: str, save: bool = False, filetypes=None):
    """
    Use Tkinter file dialog to pick input/output paths.
    Works on desktop Python with tkinter installed.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    if filetypes is None:
        filetypes = [("Audio", "*.wav *.flac *.aiff *.aif"), ("All files", "*.*")]

    if save:
        path = filedialog.asksaveasfilename(title=title, defaultextension=".wav", filetypes=filetypes)
    else:
        path = filedialog.askopenfilename(title=title, filetypes=filetypes)

    root.destroy()
    return path or None


def main():
    parser = argparse.ArgumentParser(description="Scheme-A vocal remover (Mid/Side center attenuation).")
    parser.add_argument("-i", "--input", type=str, default=None, help="Input audio file (stereo preferred).")
    parser.add_argument("-o", "--output", type=str, default=None, help="Output audio file path (wav recommended).")
    parser.add_argument(
        "--mode",
        choices=["remove", "extract"],
        default="remove",
        help="Processing mode: remove (karaoke) or extract (approx vocal stem).",
    )
    parser.add_argument("--atten_db", type=float, default=-18.0, help="Center attenuation in dB (negative).")
    parser.add_argument("--boost_db", type=float, default=6.0, help="Center boost in dB for extract mode.")
    parser.add_argument("--fullband", action="store_true", help="Attenuate full Mid band (more aggressive).")
    parser.add_argument(
        "--audacity_mode",
        action="store_true",
        help="In remove mode, use hard center cancel (Audacity-like).",
    )
    parser.add_argument("--low", type=float, default=120.0, help="Band low Hz (only if not --fullband).")
    parser.add_argument("--high", type=float, default=7000.0, help="Band high Hz (only if not --fullband).")
    args = parser.parse_args()

    in_path = args.input
    out_path = args.output

    if not in_path:
        in_path = pick_file_dialog("Select input audio (stereo recommended)", save=False)
    if not in_path:
        raise SystemExit("No input selected. Provide --input or use GUI dialog.")

    if not out_path:
        # default output next to input
        base, _ = os.path.splitext(in_path)
        if args.mode == "remove":
            if args.audacity_mode:
                out_path_default = base + ".karaoke_audacity_hardcancel.wav"
            else:
                out_path_default = base + f".karaoke_ms_{int(abs(args.atten_db))}dB.wav"
        else:
            out_path_default = base + f".vocal_ms_{int(abs(args.boost_db))}dB.wav"
        out_path = pick_file_dialog("Select output file", save=True) or out_path_default

    x, sr = sf.read(in_path, always_2d=False)
    if args.mode == "remove":
        if args.audacity_mode:
            y = remove_center_vocals_hard_cancel_ms(
                x=x,
                sr=sr,
                only_band=(not args.fullband),
                band_low_hz=args.low,
                band_high_hz=args.high,
            )
        else:
            y = remove_center_vocals_ms(
                x=x,
                sr=sr,
                center_atten_db=args.atten_db,
                only_band=(not args.fullband),
                band_low_hz=args.low,
                band_high_hz=args.high,
            )
    else:
        y = extract_center_vocals_ms(
            x=x,
            sr=sr,
            center_boost_db=args.boost_db,
            only_band=(not args.fullband),
            band_low_hz=args.low,
            band_high_hz=args.high,
        )

    sf.write(out_path, y, sr)
    print(f"Saved: {out_path}")
    print(
        f"Params: mode={args.mode}, atten_db={args.atten_db}, "
        f"boost_db={args.boost_db}, audacity_mode={args.audacity_mode}, "
        f"fullband={args.fullband}, band=[{args.low},{args.high}] Hz"
    )


if __name__ == "__main__":
    main()
