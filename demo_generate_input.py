import numpy as np
import soundfile as sf


def synth_demo(sr=44100, dur_s=8.0):
    t = np.arange(int(sr * dur_s)) / sr

    # "Vocal" (center): harmonic-ish tone + slow vibrato
    f0 = 220.0
    vibr = 5.0 * np.sin(2 * np.pi * 5.0 * t)
    vocal = (
        0.25 * np.sin(2 * np.pi * (f0 + vibr) * t)
        + 0.12 * np.sin(2 * np.pi * 2 * (f0 + vibr) * t)
        + 0.08 * np.sin(2 * np.pi * 3 * (f0 + vibr) * t)
    )

    # "Instruments": left and right different chords / arps
    inst_L = 0.18 * np.sin(2 * np.pi * 330.0 * t) + 0.10 * np.sin(2 * np.pi * 440.0 * t)
    inst_R = 0.18 * np.sin(2 * np.pi * 392.0 * t) + 0.10 * np.sin(2 * np.pi * 494.0 * t)

    # Add a bit of stereo "room" (simple decorrelated noise) to make it more realistic
    rng = np.random.default_rng(0)
    noise = 0.01 * rng.standard_normal(t.shape[0])
    room_L = noise
    room_R = np.roll(noise, 37)  # small delay = decorrelation

    # Mix: center vocal equally to L/R
    L = inst_L + room_L + vocal
    R = inst_R + room_R + vocal

    # normalize
    mx = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-9)
    L /= mx * 1.05
    R /= mx * 1.05

    return np.stack([L, R], axis=1).astype(np.float32), sr


if __name__ == "__main__":
    x, sr = synth_demo()
    sf.write("demo_input.wav", x, sr)
    print("Generated: demo_input.wav")