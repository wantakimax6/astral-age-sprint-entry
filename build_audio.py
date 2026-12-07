#!/usr/bin/env python3
"""Synthesize an original 80s New Age synth-pad score for Astral Age.

All sound is synthesized here from sine waves — no samples, no borrowed
music. Chord progression (15 s each): Cmaj9 -> Am9 -> Fmaj9 -> Gadd9,
with a slow pentatonic bell melody and a low sub drone. Output: audio.wav
(44.1 kHz stereo, 60 s).
"""
import os
import numpy as np
from scipy.io import wavfile

SR = 44100
DUR = 60.0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")

def note_freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)

# chords as MIDI numbers (C4=60)
CHORDS = [
    [48, 55, 59, 62, 64, 71],   # Cmaj9
    [45, 52, 57, 60, 64, 71],   # Am9
    [41, 48, 53, 57, 60, 65],   # Fmaj9
    [43, 50, 55, 59, 62, 66],   # Gadd9
]
# pentatonic bell melody: (time_s, midi, dur_s)
MELODY = [
    (2.0, 76, 3.0), (5.5, 79, 3.0), (9.0, 83, 4.0), (13.5, 79, 3.0),
    (17.0, 74, 3.0), (20.5, 76, 3.0), (24.0, 81, 4.0), (28.5, 79, 3.0),
    (32.0, 83, 3.0), (35.5, 86, 4.0), (40.0, 83, 3.0), (43.5, 79, 3.0),
    (47.0, 81, 3.0), (50.5, 86, 4.0), (55.0, 88, 5.0), (58.0, 83, 2.0),
]

def main():
    n = int(SR * DUR)
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros(n, dtype=np.float64)

    # --- pads: one chord per 15 s, crossfaded, detuned saws approximated
    # by summed harmonics with slow attack/release and gentle LFO shimmer.
    for ci, chord in enumerate(CHORDS):
        start = ci * 15.0
        seg = np.zeros(n)
        for midi in chord:
            f = note_freq(midi)
            # fundamental + 2nd/3rd harmonics, slight detune pair
            for det, amp in ((0.0, 1.0), (0.003, 0.55)):
                ph = 2 * np.pi * f * (1 + det) * t
                seg += amp * (np.sin(ph) * 0.55 + np.sin(2 * ph) * 0.22 + np.sin(3 * ph) * 0.10)
        # envelope: 4 s attack, 4 s release at segment edges
        env = np.ones(n)
        a0 = int(start * SR); a1 = int(min(start + 4, DUR) * SR)
        env[a0:a1] = np.linspace(0, 1, a1 - a0)
        b0 = int(min(start + 11, DUR) * SR); b1 = int(min(start + 15, DUR) * SR)
        if b1 > b0:
            env[b0:b1] = np.linspace(1, 0, b1 - b0)
        env[:a0] = 0; env[b1:] = 0
        # slow shimmer LFO
        lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t + ci)
        out += seg * env * lfo * 0.05

    # --- sub drone (C2 / root of each chord, quiet)
    for ci, chord in enumerate(CHORDS):
        f = note_freq(chord[0] - 12)
        a0 = int(ci * 15 * SR); b1 = int(min((ci + 1) * 15, DUR) * SR)
        seg = np.sin(2 * np.pi * f * t)
        env = np.ones(b1 - a0)
        fa = int(3 * SR); env[:fa] = np.linspace(0, 1, fa)
        env[-fa:] = np.linspace(1, 0, fa)
        out[a0:b1] += seg[a0:b1] * env * 0.06

    # --- bell melody: sine + harmonic, exponential decay
    for start, midi, dur in MELODY:
        f = note_freq(midi)
        s0 = int(start * SR); s1 = int(min(start + dur, DUR) * SR)
        tt = np.arange(s1 - s0) / SR
        decay = np.exp(-tt * 1.1)
        bell = (np.sin(2 * np.pi * f * tt) * 0.6
                + np.sin(2 * np.pi * f * 2.76 * tt) * 0.18
                + np.sin(2 * np.pi * f * 5.4 * tt) * 0.06)
        out[s0:s1] += bell * decay * 0.22

    # --- gentle filtered-noise "wind" (very quiet, slow swell)
    rng = np.random.default_rng(5)
    noise = rng.standard_normal(n)
    # simple one-pole lowpass
    alpha = 0.02
    lp = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += alpha * (noise[i] - acc)
        lp[i] = acc
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * t / 30.0)
    out += lp * swell * 0.012

    # master fade in/out + normalize
    out[: int(1.5 * SR)] *= np.linspace(0, 1, int(1.5 * SR))
    out[-int(3 * SR):] *= np.linspace(1, 0, int(3 * SR))
    peak = np.max(np.abs(out))
    out = out / peak * 0.85
    stereo = np.stack([out, out], axis=1)
    wavfile.write(OUT, SR, (stereo * 32767).astype(np.int16))
    print("wrote", OUT, "peak", round(float(peak), 3))

if __name__ == "__main__":
    main()
