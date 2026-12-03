#!/usr/bin/env python3
"""Gera um Reel animado (motion graphics / tipografia cinética) a partir de um roteiro JSON.

Uso:
  python3 animate.py roteiro.json -o reel.mp4 [--preview-frame 2.0 capa.png]

Formato do roteiro (veja templates/storyboard_exemplo.json):
{
  "fps": 30,
  "handle": "@seuperfil",
  "palette": {"bg": ["#0F172A", "#6D28D9"], "text": "#FFFFFF", "accent": "#FACC15"},
  "font": "Inter:style=Black",          (opcional)
  "music": "trilha.mp3", "music_volume": 0.9,   (opcional)
  "progress_bar": true,
  "scenes": [
    {"text": "Você está postando ERRADO", "duration": 2.2, "anim": "words",
     "highlight": ["ERRADO"], "size": 110},
    {"text": "Faça isso", "subtitle": "e veja o alcance subir", "anim": "pop"},
    {"text": "Salva esse vídeo", "anim": "slide_up", "bg": ["#111827", "#DC2626"]}
  ]
}
Animações: words (palavra por palavra), pop, slide_up, typewriter, zoom, list (itens com "•" um a um).
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import die, find_font, hex_to_rgb, require  # noqa: E402

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    die("Pillow não instalado: pip install pillow")

W, H = 1080, 1920
MARGIN = 90


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    t = min(max(t, 0), 1)
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out_cubic(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


def gradient(c1, c2, size=(W, int(H * 1.4))):
    """Gradiente vertical maior que a tela para permitir movimento lento."""
    w, h = size
    base = Image.new("RGB", (1, h))
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    for y in range(h):
        k = y / (h - 1)
        base.putpixel((0, y), tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3)))
    return base.resize((w, h))


class Renderer:
    def __init__(self, story):
        self.story = story
        self.fps = int(story.get("fps", 30))
        pal = story.get("palette", {})
        self.bg = pal.get("bg", ["#0F172A", "#6D28D9"])
        self.text_color = hex_to_rgb(pal.get("text", "#FFFFFF"))
        self.accent = hex_to_rgb(pal.get("accent", "#FACC15"))
        self.font_path = find_font(story.get("font"))
        self.fonts = {}
        self.grad_cache = {}
        rnd = random.Random(7)
        self.particles = [(rnd.random() * W, rnd.random() * H, rnd.uniform(6, 22), rnd.uniform(0.2, 0.8))
                          for _ in range(26)]
        self.total = sum(float(s.get("duration", 2.5)) for s in story["scenes"])

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = ImageFont.truetype(self.font_path, size)
        return self.fonts[size]

    def background(self, colors, t):
        key = tuple(colors)
        if key not in self.grad_cache:
            self.grad_cache[key] = gradient(*colors[:2])
        g = self.grad_cache[key]
        off = int((math.sin(t * 0.6) * 0.5 + 0.5) * (g.height - H))
        img = g.crop((0, off, W, off + H)).convert("RGBA")
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for (x, y, r, sp) in self.particles:
            yy = (y - t * 60 * sp) % H
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, 28))
        return Image.alpha_composite(img, layer)

    def layout(self, words, size, max_w):
        f = self.font(size)
        space = f.getlength(" ")
        lines, cur, cur_w = [], [], 0
        for w in words:
            ww = f.getlength(w)
            if cur and cur_w + space + ww > max_w:
                lines.append(cur)
                cur, cur_w = [w], ww
            else:
                cur_w = cur_w + space + ww if cur else ww
                cur.append(w)
        if cur:
            lines.append(cur)
        return lines

    def fit_size(self, groups, size):
        """groups: lista de listas de palavras; cada grupo começa em linha nova."""
        while True:
            lines = [ln for grp in groups for ln in self.layout(grp, size, W - 2 * MARGIN)]
            if len(lines) * size * 1.2 < H * 0.5 or size <= 40:
                return size, lines
            size -= 6

    def draw_text_block(self, img, scene, lt, dur):
        text = scene.get("text", "")
        anim = scene.get("anim", "words")
        highlight = {h.lower().strip(".,!?") for h in scene.get("highlight", [])}
        items = text.split("|") if anim == "list" else None
        words = text.replace("|", " ").split()
        groups = [it.split() for it in items] if items else [words]
        size, lines = self.fit_size(groups, int(scene.get("size", 100)))
        f = self.font(size)
        lh = int(size * 1.2)
        block_h = len(lines) * lh
        y0 = int(H * float(scene.get("y", 0.42))) - block_h // 2

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        out_fade = 1.0 - ease_out_cubic((lt - (dur - 0.22)) / 0.22) if lt > dur - 0.22 else 1.0

        idx = 0
        n_words = max(len(words), 1)
        per_word = min(0.28, max(0.08, (dur * 0.55) / n_words))
        list_bounds = []
        if items:
            acc = 0
            for it in items:
                cnt = len(it.split())
                list_bounds.append((acc, acc + cnt))
                acc += cnt

        for li, line in enumerate(lines):
            line_w = sum(f.getlength(w) for w in line) + f.getlength(" ") * (len(line) - 1)
            x = (W - line_w) / 2
            y = y0 + li * lh
            for w in line:
                if anim == "words":
                    p = ease_out_back((lt - idx * per_word) / 0.25)
                elif anim == "list":
                    item_i = next(i for i, (a, b) in enumerate(list_bounds) if a <= idx < b)
                    p = ease_out_cubic((lt - item_i * (dur * 0.7 / len(items))) / 0.3)
                elif anim == "typewriter":
                    chars_visible = lt * 22
                    before = sum(len(x) + 1 for x in words[:idx])
                    p = 1.0 if chars_visible > before + len(w) else (0.0 if chars_visible < before else 0.6)
                elif anim == "pop":
                    p = ease_out_back(lt / 0.35)
                elif anim == "slide_up":
                    p = ease_out_cubic(lt / 0.45)
                else:  # zoom
                    p = ease_out_cubic(lt / 0.5)
                p = max(p, 0)
                alpha = int(255 * min(p, 1) * out_fade)
                key = w.lower().strip(".,!?:;")
                color = self.accent if key in highlight else self.text_color
                dy = 0
                if anim in ("slide_up", "list"):
                    dy = int((1 - min(p, 1)) * 120)
                elif anim == "words":
                    dy = int((1 - min(p, 1.2)) * 40)
                if alpha > 0:
                    if anim in ("pop", "zoom", "words") and p < 1.0:
                        s = max(0.3, p if anim != "zoom" else 0.6 + 0.4 * p)
                        wf = self.font(max(8, int(size * s)))
                        ww, wwf = f.getlength(w), wf.getlength(w)
                        d.text((x + (ww - wwf) / 2, y + dy + (size - size * s) / 2), w, font=wf,
                               fill=color + (alpha,), stroke_width=4, stroke_fill=(0, 0, 0, alpha // 2))
                    else:
                        d.text((x, y + dy), w, font=f, fill=color + (alpha,),
                               stroke_width=4, stroke_fill=(0, 0, 0, alpha // 2))
                x += f.getlength(w) + f.getlength(" ")
                idx += 1

        sub = scene.get("subtitle")
        if sub:
            sf = self.font(max(54, int(size * 0.55)))
            p = ease_out_cubic((lt - 0.35) / 0.4)
            a = int(255 * max(0, min(p, 1)) * out_fade)
            sw = sf.getlength(sub)
            if sw > W - 2 * MARGIN:
                sf = self.font(int(sf.size * (W - 2 * MARGIN) / sw))
                sw = sf.getlength(sub)
            d.text(((W - sw) / 2, y0 + block_h + 40 + (1 - max(0, min(p, 1))) * 40), sub, font=sf,
                   fill=(255, 255, 255, int(a * 0.85)))
        return Image.alpha_composite(img, layer)

    def frame(self, t):
        acc = 0.0
        for scene in self.story["scenes"]:
            dur = float(scene.get("duration", 2.5))
            if t < acc + dur or scene is self.story["scenes"][-1]:
                lt = t - acc
                break
            acc += dur
        img = self.background(scene.get("bg", self.bg), t)
        img = self.draw_text_block(img, scene, lt, dur)
        d = ImageDraw.Draw(img)
        if self.story.get("progress_bar", True):
            d.rectangle((0, 0, int(W * min(t / self.total, 1)), 12), fill=self.accent + (255,))
        handle = self.story.get("handle")
        if handle:
            hf = self.font(38)
            d.text(((W - hf.getlength(handle)) / 2, H - 170), handle, font=hf, fill=(255, 255, 255, 200))
        return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--preview-frame", nargs=2, metavar=("SEGUNDO", "PNG"),
                    help="Só salva um quadro (para revisar/capa) e sai")
    args = ap.parse_args()

    with open(args.storyboard, encoding="utf-8") as fh:
        story = json.load(fh)
    if not story.get("scenes"):
        die("roteiro sem 'scenes'")
    r = Renderer(story)

    if args.preview_frame:
        r.frame(float(args.preview_frame[0])).save(args.preview_frame[1])
        print(f"OK -> {args.preview_frame[1]}")
        return

    require("ffmpeg")
    base_dir = os.path.dirname(os.path.abspath(args.storyboard))
    music = story.get("music")
    if music and not os.path.isabs(music):
        music = os.path.join(base_dir, music)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(r.fps), "-i", "-"]
    if music:
        if not os.path.exists(music):
            die(f"música não encontrada: {music}")
        vol = story.get("music_volume", 0.9)
        cmd += ["-stream_loop", "-1", "-i", music, "-filter_complex",
                f"[1:a]volume={vol},atrim=0:{r.total},afade=t=out:st={max(0, r.total - 1.5)}:d=1.5,"
                "loudnorm=I=-14:TP=-1.5[a]", "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:  # trilha silenciosa: o Instagram aceita melhor vídeos com faixa de áudio
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-t", f"{r.total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.output]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(r.total * r.fps))
    for i in range(n):
        proc.stdin.write(r.frame(i / r.fps).tobytes())
        if i % (r.fps * 2) == 0:
            print(f"\rrenderizando {i}/{n} quadros", end="", file=sys.stderr)
    proc.stdin.close()
    if proc.wait() != 0:
        die("ffmpeg falhou")
    print(f"\nOK -> {args.output} ({r.total:.1f}s)")


if __name__ == "__main__":
    main()
