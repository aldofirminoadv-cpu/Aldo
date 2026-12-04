#!/usr/bin/env python3
"""Narração por IA para os roteiros do explainer.py.

Lê o campo "say" de cada cena, gera a voz (edge-tts, vozes neurais pt-BR grátis), ajusta a duração
de cada cena ao tamanho da fala, monta um único arquivo de narração e grava o tempo exato de cada
palavra para a legenda palavra a palavra. Saída: um novo roteiro pronto para o explainer.py.

  pip install edge-tts          # uma vez (precisa de internet na hora de gerar a voz)
  python3 narrate.py roteiro.json -o roteiro_narrado.json [--voice pt-BR-AntonioNeural] [--rate +8%]
  python3 explainer.py roteiro_narrado.json -o reel.mp4

Vozes pt-BR boas: pt-BR-AntonioNeural (masc.), pt-BR-FranciscaNeural (fem.), pt-BR-ThalitaMultilingualNeural.
--engine kokoro usa a voz Kokoro (open source, roda no próprio computador, sem internet depois do 1º download
  de ~350 MB em ~/.cache/reels-studio/kokoro):  pip install kokoro-onnx soundfile
  vozes pt-BR: pm_alex (masc., padrão), pm_santa (masc.), pf_dora (fem.).
--engine test gera silêncio com tempos estimados (para testar sem internet).
--audio voz.mp3 usa uma gravação SUA (uma só, cenas em ordem) no lugar da IA: as durações das cenas
viram proporcionais ao texto; para legendas exatas, transcreva e passe captions.srt no roteiro.

Regras: voz sintética NÃO pode imitar pessoa real (deepfake é proibido pela Res. TSE 23.610/2019) e o post
deve ser marcado como conteúdo com IA. Para o vereador falar, use a gravação dele (--audio).
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import die, probe, require  # noqa: E402


def spread(text, t0, t1):
    ws = text.split()
    tot = sum(len(w) + 2 for w in ws) or 1
    out, t = [], t0
    for w in ws:
        d = (t1 - t0) * (len(w) + 2) / tot
        out.append({"w": w, "t0": round(t, 3), "t1": round(t + d, 3)})
        t += d
    return out


async def tts_edge(text, voice, rate, path):
    import edge_tts
    try:
        com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    except TypeError:            # versões antigas já mandam WordBoundary por padrão
        com = edge_tts.Communicate(text, voice, rate=rate)
    words = []
    with open(path, "wb") as fh:
        async for ch in com.stream():
            if ch["type"] == "audio":
                fh.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                t0 = ch["offset"] / 1e7
                words.append({"w": ch["text"], "t0": round(t0, 3), "t1": round(t0 + ch["duration"] / 1e7, 3)})
    return words


KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
_kokoro = None


def kokoro_model():
    global _kokoro
    if _kokoro is None:
        try:
            from kokoro_onnx import Kokoro
        except ImportError:
            die("instale a voz Kokoro com:  pip install kokoro-onnx soundfile")
        d = os.environ.get("KOKORO_DIR", os.path.expanduser("~/.cache/reels-studio/kokoro"))
        os.makedirs(d, exist_ok=True)
        for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            dst = os.path.join(d, f)
            if not os.path.exists(dst):
                import urllib.request
                print(f"baixando {f} (uma vez só)...", file=sys.stderr)
                urllib.request.urlretrieve(KOKORO_URL + f, dst + ".part")
                os.replace(dst + ".part", dst)
        _kokoro = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    return _kokoro


def tts_kokoro(text, voice, rate, path):
    """Gera frase a frase: o tempo de cada frase é exato e as palavras são distribuídas dentro dela."""
    import re
    import numpy as np
    import soundfile as sf
    k = kokoro_model()
    if not voice.startswith(("pm_", "pf_")):
        voice = "pm_alex"
    speed = 1.0 + float(rate.strip("%")) / 100 if rate else 1.0
    parts = [p.strip() for p in re.findall(r"[^,.;:!?]+[,.;:!?]*", text) if p.strip()]
    audio, words, t, sr = [], [], 0.0, 24000
    for p in parts:
        a, sr = k.create(p, voice=voice, speed=speed, lang="pt-br")
        nz = np.nonzero(np.abs(a) > 0.01)[0]                 # tira o silêncio das pontas
        if len(nz):
            a = a[max(0, nz[0] - int(0.02 * sr)): nz[-1] + int(0.04 * sr)]
        d = len(a) / sr
        words += spread(p, t, t + d)
        pause = 0.28 if p[-1] in ".!?" else 0.16 if p[-1] in ",;:" else 0.06
        audio += [a, np.zeros(int(pause * sr), dtype=a.dtype)]
        t += d + pause
    sf.write(path, np.concatenate(audio[:-1]), sr, format="WAV")
    return words


def synth(text, args, path):
    if args.engine == "kokoro":
        return tts_kokoro(text, args.voice, args.rate, path)
    if args.engine == "test":
        dur = max(1.0, len(text) / 15.0)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
                        "-t", f"{dur:.2f}", path], check=True)
        return spread(text, 0, dur)
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        die("instale a voz por IA com:  pip install edge-tts   (ou use --audio com sua gravação)")
    try:
        words = asyncio.run(tts_edge(text, args.voice, args.rate, path))
    except Exception as e:  # sem internet, serviço fora etc.
        die(f"falha ao gerar a voz ({e}). Confira a internet ou use --audio com uma gravação.")
    return words


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--voice", default="pt-BR-AntonioNeural")
    ap.add_argument("--rate", default="+8%", help="velocidade da fala (+10%% = mais rápido, ritmo de Reels)")
    ap.add_argument("--pad", type=float, default=0.35, help="respiro (s) depois de cada fala")
    ap.add_argument("--engine", choices=["edge", "kokoro", "test"], default="edge")
    ap.add_argument("--audio", help="gravação própria com todas as falas em ordem")
    args = ap.parse_args()
    require("ffmpeg")

    base = os.path.dirname(os.path.abspath(args.storyboard))
    out_base = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_base, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.output))[0]
    with open(args.storyboard, encoding="utf-8") as fh:
        story = json.load(fh)
    scenes = story["scenes"]
    lead = 0.12                                         # a fala começa logo após o corte

    if args.audio:
        total = probe(args.audio)["duration"]
        texts = [sc.get("say", "") for sc in scenes]
        chars = sum(len(t) for t in texts if t) or 1
        words, t = [], 0.0
        for sc, tx in zip(scenes, texts):
            if tx:
                d = total * len(tx) / chars
                sc["duration"] = round(max(float(sc.get("min_duration", 1.2)), d), 3)
                words += [{**w, "s": len(words) and words[-1]["s"] + 1 or 0} for w in spread(tx, t, t + d)]
            t += float(sc.get("duration", 3))
        narration = os.path.abspath(args.audio)
    else:
        tmp = tempfile.mkdtemp(prefix="narr_")
        parts, words, t = [], [], 0.0
        for i, sc in enumerate(scenes):
            tx = sc.get("say")
            if tx:
                path = os.path.join(tmp, f"s{i:02d}." + ("wav" if args.engine == "kokoro" else "mp3"))
                ws = synth(tx, args, path)
                d = probe(path)["duration"]
                sc["duration"] = round(max(float(sc.get("min_duration", 1.5)), lead + d + args.pad), 3)
                parts.append((path, t + lead))
                words += [{"w": w["w"], "t0": round(t + lead + w["t0"], 3), "t1": round(t + lead + w["t1"], 3), "s": i}
                          for w in ws]
                print(f"cena {i + 1}: {d:.1f}s de fala -> cena de {sc['duration']:.1f}s", file=sys.stderr)
            t += float(sc.get("duration", 3))
        if not parts:
            die("nenhuma cena tem 'say'")
        narration = os.path.join(out_base, f"{stem}_voz.m4a")
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for p, _ in parts:
            cmd += ["-i", p]
        chains = [f"[{k}:a]aresample=48000,adelay={int(st * 1000)}|{int(st * 1000)}[a{k}]" for k, (_, st) in enumerate(parts)]
        chains.append("".join(f"[a{k}]" for k in range(len(parts))) +
                      f"amix=inputs={len(parts)}:normalize=0,apad,atrim=0:{t:.3f}[out]")
        cmd += ["-filter_complex", ";".join(chains), "-map", "[out]", "-c:a", "aac", "-b:a", "160k", narration]
        subprocess.run(cmd, check=True)

    words_path = os.path.join(out_base, f"{stem}_palavras.json")
    with open(words_path, "w", encoding="utf-8") as fh:
        json.dump(words, fh, ensure_ascii=False, indent=0)
    # caminhos relativos ao novo roteiro; mídias continuam apontando para os originais
    rel = lambda p: os.path.relpath(p, out_base)  # noqa: E731
    for sc in scenes:
        for holder in [sc.get("bg") if isinstance(sc.get("bg"), dict) else {}] + sc.get("elements", []):
            for key in ("src", "image", "video", "photo", "avatar"):
                v = holder.get(key)
                if isinstance(v, str) and not os.path.isabs(v) and not v.startswith("marca:"):
                    holder[key] = rel(os.path.join(base, v))
            for it in holder.get("items", []) if isinstance(holder.get("items"), list) else []:
                if isinstance(it, dict) and isinstance(it.get("src"), str) and not os.path.isabs(it["src"]) \
                        and not it["src"].startswith("marca:"):
                    it["src"] = rel(os.path.join(base, it["src"]))
    for el in (e for sc in scenes for e in sc.get("elements", []) if e.get("type") == "collage"):
        el["items"] = [rel(os.path.join(base, it)) if isinstance(it, str) and not os.path.isabs(it)
                       and not it.startswith("marca:") else it
                       for it in el["items"]]
    if story.get("music") and not os.path.isabs(story["music"]) and not story["music"].startswith("marca:"):
        story["music"] = rel(os.path.join(base, story["music"]))
    story["narration"] = rel(narration)
    cap = story.get("captions") if isinstance(story.get("captions"), dict) else {}
    cap["words"] = rel(words_path)
    story["captions"] = cap
    story.setdefault("music_volume", 0.15)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(story, fh, ensure_ascii=False, indent=2)
    print(f"OK -> {args.output} ({sum(float(s.get('duration', 3)) for s in scenes):.1f}s, voz: {rel(narration)})")


if __name__ == "__main__":
    main()
