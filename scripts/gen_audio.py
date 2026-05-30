#!/usr/bin/env python3
# Generate a placeholder pingtan-flavored WAV (no external deps).
# Pentatonic plucked-string melody, ~45s, three sections (起/承/转合).
# Joe will replace public/assets/audio/placeholder.wav with the real track.

import math
import struct
import wave
import random

SR = 44100
OUT = "public/assets/audio/placeholder.wav"
random.seed(20240601)

# Pentatonic scale (C major pentatonic) across two octaves, Hz
BASE = [261.63, 293.66, 329.63, 392.00, 440.00]
SCALE = [f * o for o in (0.5, 1.0, 2.0) for f in BASE]


def pluck(freq, dur, amp=0.5):
    """Karplus-strong-ish plucked tone via decaying harmonics."""
    n = int(SR * dur)
    out = [0.0] * n
    decay = math.exp(-3.2 / (SR * dur))  # per-sample decay
    env_amp = amp
    for i in range(n):
        t = i / SR
        # 3 harmonics with falling weight -> string-like timbre
        s = (
            math.sin(2 * math.pi * freq * t)
            + 0.45 * math.sin(2 * math.pi * freq * 2 * t)
            + 0.22 * math.sin(2 * math.pi * freq * 3 * t)
        )
        # pluck attack + exponential decay
        attack = min(1.0, t / 0.006)
        out[i] = s * env_amp * attack
        env_amp *= decay
    return out


def section(notes, note_dur_range, density, amp, pitch_lo, pitch_hi):
    """Build a section: sequence of plucks within a pitch window."""
    buf = []
    candidates = [f for f in SCALE if pitch_lo <= f <= pitch_hi]
    if not candidates:
        candidates = SCALE
    for _ in range(notes):
        freq = random.choice(candidates)
        dur = random.uniform(*note_dur_range)
        tone = pluck(freq, dur, amp * random.uniform(0.7, 1.0))
        # slight gap between notes
        gap = int(SR * random.uniform(0.0, 0.08))
        buf.extend(tone)
        buf.extend([0.0] * gap)
    return buf


# 起：sparse, low-mid, calm
s1 = section(16, (0.5, 0.9), density=1, amp=0.42, pitch_lo=130, pitch_hi=400)
# 承：denser, mid, flowing
s2 = section(22, (0.35, 0.7), density=1, amp=0.46, pitch_lo=200, pitch_hi=500)
# 转合：fuller range, expressive, then settle
s3 = section(20, (0.4, 0.85), density=1, amp=0.5, pitch_lo=200, pitch_hi=900)

samples = s1 + s2 + s3

# Gentle master fade in/out
fade = int(SR * 0.4)
for i in range(min(fade, len(samples))):
    samples[i] *= i / fade
    samples[-1 - i] *= i / fade

# Normalize to avoid clipping
peak = max(1e-6, max(abs(x) for x in samples))
norm = 0.85 / peak

with wave.open(OUT, "w") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    frames = bytearray()
    for x in samples:
        v = int(max(-1.0, min(1.0, x * norm)) * 32767)
        frames += struct.pack("<h", v)
    w.writeframes(bytes(frames))

print(f"Wrote {OUT}: {len(samples)/SR:.1f}s, {len(samples)} samples")
