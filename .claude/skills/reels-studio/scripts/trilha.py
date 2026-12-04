#!/usr/bin/env python3
"""Trilha de fundo original (gerada por código, sem direitos autorais de terceiros).

  python3 trilha.py -o trilha.m4a --dur 41 [--clima animado|calmo|tenso] [--bpm 104] [--seed 1]

animado: pad + arpejo + baixo + batida leve (institucional positivo, padrão).
calmo:   pad + arpejo suave, sem batida (depoimento, prestação de contas).
tenso:   tom menor, pulso grave (boato × fato, alerta).
Use no roteiro: "music": "trilha.m4a", "music_volume": 0.15 — o explainer abaixa a música quando a voz entra.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import require  # noqa: E402

SR = 44100
PROGS = {   # graus em semitons a partir da tônica: (fundamental, acorde)
    "animado": [(0, [0, 4, 7, 11]), (7, [7, 11, 14, 17]), (9, [9, 12, 16, 19]), (5, [5, 9, 12, 16])],   # I V vi IV
    "calmo": [(0, [0, 4, 7, 14]), (5, [5, 9, 12, 16]), (9, [9, 12, 16, 19]), (7, [7, 11, 14, 17])],     # I IV vi V
    "tenso": [(0, [0, 3, 7, 10]), (8, [8, 12, 15, 19]), (3, [3, 7, 10, 14]), (10, [10, 14, 17, 21])],   # i VI III VII
}


def hz(semi, base=60):          # 60 = Dó central (MIDI)
    return 440.0 * 2 ** ((base + semi - 69) / 12)


def lowpass(x, cut):
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(0, len(x), 4096):              # um polo, em blocos (rápido o bastante)
        blk = x[i:i + 4096]
        out = np.empty_like(blk)
        for j, v in enumerate(blk):
            acc = (1 - a) * v + a * acc
            out[j] = acc
        y[i:i + 4096] = out
    return y


def tone(f, n, harm=(1.0,), detune=0.0):
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, amp in enumerate(harm, 1):
        s += amp * np.sin(2 * np.pi * f * k * t)
        if detune:
            s += amp * np.sin(2 * np.pi * f * k * (1 + detune) * t)
    return s


def place(buf, sig, start):
    a, r = min(len(sig) // 4, int(0.004 * SR)), min(len(sig) // 3, int(0.03 * SR))
    sig = sig.copy()
    sig[:a] *= np.linspace(0, 1, a)                   # rampa curta: sem estalo no começo
    sig[-r:] *= np.linspace(1, 0, r)                  # nem no fim
    i = int(start * SR)
    if i >= len(buf):
        return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig)] += sig


def compose(dur, clima, bpm, key, seed):
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    bar = 4 * beat
    n = int((dur + 0.5) * SR)
    pad, arp_l, arp_r, bass, drums = (np.zeros(n) for _ in range(5))
    prog = PROGS[clima]
    nbars = int(dur / bar) + 2
    for b in range(nbars):
        t0 = b * bar
        root, chord = prog[b % len(prog)]
        # pad: acorde sustentado, ataque lento
        m = int(bar * SR)
        env = np.minimum(1, np.arange(m) / (0.35 * SR)) * np.minimum(1, (m - np.arange(m)) / (0.25 * SR))
        p = sum(tone(hz(c + key - 12), m, (1, .35, .15), 0.003) for c in chord[:3]) * env
        place(pad, p * 0.10, t0)
        # arpejo em colcheias
        if clima != "tenso" or b % 2:
            notes = chord + [c + 12 for c in chord]
            order = [0, 2, 1, 3, 4, 3, 2, 1] if clima == "animado" else [0, 1, 2, 3, 2, 1, 2, 3]
            for k, o in enumerate(order):
                nn = int(beat / 2 * SR * 1.6)
                e = np.exp(-np.arange(nn) / (0.16 * SR))
                s = tone(hz(notes[o] + key), nn, (1, .25, .08)) * e * (0.09 if clima != "calmo" else 0.07)
                s *= 0.85 + 0.3 * rng.random()
                place(arp_l if k % 2 else arp_r, s, t0 + k * beat / 2)
        # baixo
        for k in range(4 if clima != "calmo" else 1):
            nn = int(beat * SR * (1 if clima != "calmo" else 4))
            e = np.exp(-np.arange(nn) / ((0.35 if clima != "calmo" else 1.2) * SR))
            place(bass, tone(hz(root + key - 24), nn, (1, .3)) * e * 0.22, t0 + k * beat)
        # batida (entra no 3º compasso)
        if clima != "calmo" and b >= 2:
            for k in range(4):
                tk = t0 + k * beat
                if k in (0, 2) or clima == "tenso":
                    nn = int(0.25 * SR)
                    tt = np.arange(nn) / SR
                    kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
                    place(drums, kick * 0.35, tk)
                if clima == "animado":
                    nn = int(0.05 * SR)
                    hat = rng.standard_normal(nn) * np.exp(-np.arange(nn) / (0.012 * SR))
                    hat = np.diff(hat, prepend=0)          # tira o grave do ruído
                    place(drums, hat * 0.05, tk + beat / 2)
                    if k in (1, 3):
                        nn = int(0.12 * SR)
                        clap = rng.standard_normal(nn) * np.exp(-np.arange(nn) / (0.03 * SR))
                        place(drums, np.diff(clap, prepend=0) * 0.06, tk)
    pad = lowpass(pad, 1800)
    L = pad + arp_l * 1.0 + arp_r * 0.55 + bass + drums
    R = pad + arp_r * 1.0 + arp_l * 0.55 + bass + drums
    st = np.stack([L, R], 1)[:int(dur * SR)]
    fade_in, fade_out = int(1.0 * SR), int(2.0 * SR)
    st[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    st[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    return st / (np.abs(st).max() + 1e-9) * 0.89


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--dur", type=float, required=True, help="duração em segundos (a do vídeo)")
    ap.add_argument("--clima", choices=list(PROGS), default="animado")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--tom", type=int, default=2, help="tônica em semitons acima de Dó (2 = Ré)")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    require("ffmpeg")
    bpm = a.bpm or {"animado": 104, "calmo": 80, "tenso": 92}[a.clima]
    st = compose(a.dur, a.clima, bpm, a.tom, a.seed)
    tmp = os.path.join(tempfile.mkdtemp(prefix="trilha_"), "t.wav")
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "aac", "-b:a", "192k", a.output], check=True)
    print(f"OK -> {a.output} ({a.dur:.1f}s, {a.clima}, {bpm:.0f} bpm)")


if __name__ == "__main__":
    main()
