"""Makes the bedroom panel's spoken alarm clips: 16 kHz, mono, 16 bit WAV.

Usage: make_clips.py <voice.onnx> <output folder>
Needs piper-tts, numpy and scipy. Voice used: en_US-ljspeech-high (public domain data set).
"""

import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt
from piper import PiperVoice, SynthesisConfig

CLIPS = {
    "furnace": "The furnace is not heating.",
    "power": "The house power is out.",
    "family": "Motion in the family room.",
}
RATE = 16000  # must equal the speaker's rate in the yaml

voice = PiperVoice.load(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
cfg = SynthesisConfig(
    length_scale=1.15, noise_scale=0.4, noise_w_scale=0.4
)  # a little slow, little variation

for name, text in CLIPS.items():
    chunks = list(voice.synthesize(text, syn_config=cfg))
    x = np.concatenate([c.audio_float_array for c in chunks]).astype(np.float64)
    x = resample_poly(x, RATE, chunks[0].sample_rate)
    x = sosfiltfilt(
        butter(2, 250, "highpass", fs=RATE, output="sos"), x
    )  # a 1 W speaker cannot play the lows
    loud = np.flatnonzero(np.abs(x) > 0.02 * np.abs(x).max())
    x = x[max(0, loud[0] - 320) : loud[-1] + 1600]  # 20 ms before, 100 ms after
    # Even the level out, so that quiet syllables carry at the lowest volume: 20 ms envelope, 3:1 above -30 dB
    env = np.sqrt(np.convolve(x**2, np.ones(320) / 320, "same")) + 1e-9
    ref = env.max()
    level = 20 * np.log10(env / ref)
    x *= 10 ** (np.where(level > -30, -level * 2 / 3, 20) / 20) * np.where(
        level > -45, 1, 0.1
    )
    x = np.tanh(1.6 * x / np.abs(x).max())  # soft limit
    x *= 0.89 / np.abs(x).max()  # peak at -1 dB
    x[:80] *= np.linspace(0, 1, 80)
    x[-800:] *= np.linspace(1, 0, 800)
    pcm = np.round(x * 32767).astype("<i2")
    with wave.open(str(out / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    rms = 20 * np.log10(np.sqrt(np.mean((pcm / 32768) ** 2)))
    print(
        f"{name}: {len(pcm) / RATE:.2f} s, {pcm.nbytes} bytes, peak {np.abs(pcm).max()}, rms {rms:.1f} dBFS"
    )
