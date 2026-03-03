import numpy as np
from scipy.signal import butter, sosfiltfilt


def _to_stereo(x: np.ndarray) -> np.ndarray:
    """Ensure shape (N, 2). If mono, duplicate."""
    if x.ndim == 1:
        return np.stack([x, x], axis=1)
    if x.ndim == 2 and x.shape[1] == 2:
        return x
    raise ValueError(f"Expected mono (N,) or stereo (N,2). Got shape={x.shape}")


def _bandpass_sos(sr: int, low_hz: float, high_hz: float, order: int = 4):
    nyq = 0.5 * sr
    low = max(1.0, low_hz) / nyq
    high = min(high_hz, nyq - 1.0) / nyq
    if not (0 < low < high < 1):
        raise ValueError(f"Invalid bandpass: low={low_hz}Hz high={high_hz}Hz for sr={sr}")
    return butter(order, [low, high], btype="bandpass", output="sos")


def _soft_clip_stereo(y: np.ndarray) -> np.ndarray:
    # Keep output bounded when input level is too hot.
    return np.tanh(y).astype(np.float32)


def remove_center_vocals_ms(
    x: np.ndarray,
    sr: int,
    center_atten_db: float = -18.0,
    only_band: bool = True,
    band_low_hz: float = 120.0,
    band_high_hz: float = 7000.0,
) -> np.ndarray:
    """
    Scheme A: Mid/Side center attenuation (classic 'center cancel' / 'keep sides').
    - x: mono (N,) or stereo (N,2)
    - center_atten_db: attenuation applied to Mid (center) signal, e.g. -12 to -30 dB
    - only_band: if True, attenuate center mainly within [band_low_hz, band_high_hz]
                 to reduce bass/kick damage and keep some low-end stability.

    Returns stereo (N,2) float32 in [-1, 1] roughly.
    """
    xs = _to_stereo(x).astype(np.float64)
    L = xs[:, 0]
    R = xs[:, 1]

    # Mid/Side
    M = 0.5 * (L + R)
    S = 0.5 * (L - R)

    # Convert dB attenuation to linear gain
    g = 10.0 ** (center_atten_db / 20.0)  # negative dB => < 1

    if only_band:
        # Apply attenuation mainly in vocal-ish band on the Mid channel.
        # Idea: split M into band + residual; attenuate band, keep residual.
        sos = _bandpass_sos(sr, band_low_hz, band_high_hz, order=4)
        M_band = sosfiltfilt(sos, M)
        M_res = M - M_band
        M_new = M_res + g * M_band
    else:
        # Attenuate whole Mid (more aggressive, more damage)
        M_new = g * M

    # Back to L/R
    L_out = M_new + S
    R_out = M_new - S

    y = np.stack([L_out, R_out], axis=1)
    return _soft_clip_stereo(y)


def remove_center_vocals_hard_cancel_ms(
    x: np.ndarray,
    sr: int,
    only_band: bool = False,
    band_low_hz: float = 120.0,
    band_high_hz: float = 7000.0,
) -> np.ndarray:
    """
    Audacity-like hard center cancel.
    - Fullband: M_new = 0 (equivalent to keeping Side only).
    - Band mode: cancel center only in [band_low_hz, band_high_hz].
    """
    xs = _to_stereo(x).astype(np.float64)
    L = xs[:, 0]
    R = xs[:, 1]

    M = 0.5 * (L + R)
    S = 0.5 * (L - R)

    if only_band:
        sos = _bandpass_sos(sr, band_low_hz, band_high_hz, order=4)
        M_band = sosfiltfilt(sos, M)
        M_res = M - M_band
        M_new = M_res
    else:
        M_new = np.zeros_like(M)

    L_out = M_new + S
    R_out = M_new - S
    y = np.stack([L_out, R_out], axis=1)
    return _soft_clip_stereo(y)


def extract_center_vocals_ms(
    x: np.ndarray,
    sr: int,
    center_boost_db: float = 6.0,
    only_band: bool = True,
    band_low_hz: float = 120.0,
    band_high_hz: float = 7000.0,
) -> np.ndarray:
    """
    Scheme B: Mid/Side center extraction (approximate vocal stem).
    - Boost the Mid in the vocal-ish band and suppress Side to isolate center content.
    - This is not source-separation quality, but practical for center-panned vocals.
    """
    xs = _to_stereo(x).astype(np.float64)
    L = xs[:, 0]
    R = xs[:, 1]

    M = 0.5 * (L + R)
    S = 0.5 * (L - R)

    g = 10.0 ** (center_boost_db / 20.0)

    if only_band:
        sos = _bandpass_sos(sr, band_low_hz, band_high_hz, order=4)
        M_band = sosfiltfilt(sos, M)
        M_res = M - M_band
        M_new = M_res + g * M_band
    else:
        M_new = g * M

    # Suppress side info to keep center dominance for an approximate vocal stem.
    s_keep = 0.15
    L_out = M_new + s_keep * S
    R_out = M_new - s_keep * S

    y = np.stack([L_out, R_out], axis=1)
    return _soft_clip_stereo(y)
