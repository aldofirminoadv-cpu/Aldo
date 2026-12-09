#!/usr/bin/env python3
"""Gera um Reel animado (1080x1920) com motion graphics, efeitos e transições a partir de um roteiro JSON.

Uso:
  python3 animate.py roteiro.json -o reel.mp4
  python3 animate.py roteiro.json -o x --preview-frame 2.0 quadro.png     # um quadro
  python3 animate.py roteiro.json -o x --contact-sheet folha.png          # folha de conferência

Roteiro (todas as chaves são opcionais, exceto "scenes"):
{
  "fps": 30, "handle": "@aldobolinha",
  "palette": {"bg": ["#0B1F4B", "#1D4ED8"], "text": "#FFFFFF", "accent": "#FACC15"},
  "font": "Inter:style=Black", "text_depth": 10,         # profundidade 3D do texto (0 = plano)
  "music": "trilha.mp3", "music_volume": 0.5, "sfx": true,  # efeitos sonoros automáticos
  "progress_bar": true,
  "scenes": [
    {
      "text": "Sua rua alaga toda vez que chove?", "subtitle": "...", "highlight": ["alaga"],
      "duration": 3, "size": 104, "y": 0.42,
      "anim": "words | pop | slide_up | typewriter | zoom | list | 3d | counter",
      "counter": {"from": 0, "to": 150, "prefix": "", "suffix": "", "decimals": 0},  # texto com {n}
      "bg": ["#111827", "#1E3A8A"],
      "media": "foto.jpg | clipe.mp4", "media_dim": 0.4,      # foto/vídeo de fundo (Ken Burns)
      "overlay": {"path": "recorte.png", "pos": [0.5, 0.78], "scale": 0.55},  # PNG transparente
      "fx": ["bricks_build", "waterfall", "rain", "confetti", "shine", "shake"],
      "transition": "cut | fade | slide | zoom | flash | glitch | wall_break | water",
      "transition_duration": 1.2,
      "checklist": {"title": "COBRANÇAS DO TRADE", "items": ["item um", "item dois"],
                    "per_item": 1.0, "footer": "+ várias outras demandas",
                    "note": "Várias demandas levadas pelo trade",
                    "note_highlight": ["trade"]},  # cartão de checklist animada (ver draw_checklist)
    }
  ]
}
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# common.py fica na raiz da skill (um nível acima de scripts/)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import die, find_font, hex_to_rgb, require  # noqa: E402

try:
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
except ImportError:
    die("Instale as dependências: pip install pillow numpy")

W, H = 1080, 1920
MARGIN = 90
# checklist animada (estilo vídeo de referência Anderson Sá, 08/12/2026)
CHECK_CARD = "#16171C"     # fundo do cartão
CHECK_GOLD = "#F0C92A"     # borda dourada e título
CHECK_GREEN = "#B2D24B"    # check e rodapé (verde da marca)
CHECK_BLUE = "#1447C4"     # palavra de destaque na pílula
CHECK_GRAY = "#9CA3AF"     # item ainda não marcado
TRANSITION_DEFAULT = {"fade": 0.4, "slide": 0.45, "zoom": 0.5, "flash": 0.35, "glitch": 0.4,
                      "wall_break": 1.3, "water": 1.2}
# fração da transição em que o conteúdo novo aparece (a animação do texto começa aí)
REVEAL = {"fade": 0.3, "slide": 0.4, "zoom": 0.3, "flash": 0.4, "glitch": 0.5, "wall_break": 0.45, "water": 0.5}


# ----------------------------------------------------------------- easing
def clamp(t, a=0.0, b=1.0):
    return max(a, min(b, t))


def ease_out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t):
    t = clamp(t)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out_bounce(t):
    t = clamp(t)
    n, d = 7.5625, 2.75
    if t < 1 / d:
        return n * t * t
    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75
    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375
    t -= 2.625 / d
    return n * t * t + 0.984375


def shade(rgb, k):
    return tuple(int(clamp(c * k, 0, 255)) for c in rgb)


# ----------------------------------------------------------------- imagens base
def gradient(c1, c2, size=(W, int(H * 1.4))):
    w, h = size
    a, b = np.array(hex_to_rgb(c1), float), np.array(hex_to_rgb(c2), float)
    k = np.linspace(0, 1, h)[:, None]
    col = (a + (b - a) * k).astype(np.uint8)[:, None, :]
    return Image.fromarray(np.repeat(col, w, axis=1), "RGB")


def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, int(img.width * s + 0.5)), max(h, int(img.height * s + 0.5))), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def perspective_coeffs(src, dst):
    """Coeficientes para Image.transform(PERSPECTIVE) mapeando dst -> src."""
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    a = np.array(m, float)
    b = np.array(src, float).reshape(8)
    return np.linalg.solve(a, b).tolist()


def paste(dst, src, x, y):
    """alpha_composite com recorte seguro nas bordas."""
    x, y = int(x), int(y)
    sx, sy = max(0, -x), max(0, -y)
    dx, dy = max(0, x), max(0, y)
    w = min(src.width - sx, dst.width - dx)
    h = min(src.height - sy, dst.height - dy)
    if w <= 0 or h <= 0:
        return dst
    dst.alpha_composite(src, (dx, dy), (sx, sy, sx + w, sy + h))
    return dst


# ----------------------------------------------------------------- tijolos
class BrickWall:
    BW, BH, GAP = 135, 66, 6

    def __init__(self, colors=None, seed=3):
        rnd = random.Random(seed)
        npr = np.random.default_rng(seed)
        colors = colors or ["#9A3412", "#B45309", "#7C2D12", "#A16207", "#92400E"]
        self.sprites = []
        bw, bh = self.BW - self.GAP, self.BH - self.GAP
        for i in range(12):
            base = np.array(hex_to_rgb(colors[i % len(colors)]), float) * rnd.uniform(0.85, 1.1)
            noise = npr.normal(0, 14, (bh, bw, 1))
            arr = np.clip(base + noise, 0, 255)
            arr[:5] = np.clip(arr[:5] * 1.35, 0, 255)          # chanfro claro em cima
            arr[:, :4] = np.clip(arr[:, :4] * 1.2, 0, 255)
            arr[-6:] = arr[-6:] * 0.55                          # sombra embaixo
            arr[:, -5:] = arr[:, -5:] * 0.7
            a = np.full((bh, bw, 1), 255.0)
            self.sprites.append(Image.fromarray(np.concatenate([arr, a], 2).astype(np.uint8), "RGBA"))
        self.bricks = []
        rows = H // self.BH + 2
        for r in range(rows):
            off = 0 if r % 2 == 0 else -self.BW // 2
            for c in range(-1, W // self.BW + 2):
                x = c * self.BW + off
                if x + self.BW < 0 or x > W:
                    continue
                self.bricks.append({
                    "x": x, "y": r * self.BH, "row": r, "s": rnd.randrange(len(self.sprites)),
                    "delay": (rows - 1 - r) / rows * 0.7 + rnd.uniform(0, 0.08),
                    "vz": rnd.uniform(0.4, 2.6), "spin": rnd.uniform(-540, 540), "jit": rnd.uniform(0.6, 1.4),
                })
        self.rows = rows
        mortar = Image.new("RGBA", (W, H), (78, 72, 66, 255))
        md = np.array(mortar)
        md[..., :3] = np.clip(md[..., :3] + npr.normal(0, 8, (H, W, 1)), 0, 255)
        self.wall = Image.fromarray(md.astype(np.uint8), "RGBA")
        for b in self.bricks:
            paste(self.wall, self.sprites[b["s"]], b["x"], b["y"])
        cracks = random.Random(seed + 1)
        self.crack_paths = []
        for k in range(14):
            ang = k / 14 * 2 * math.pi + cracks.uniform(-0.2, 0.2)
            pts, r = [(0, 0)], 0
            while r < 1400:
                r += cracks.uniform(40, 110)
                a2 = ang + cracks.uniform(-0.35, 0.35)
                pts.append((math.cos(a2) * r, math.sin(a2) * r))
            self.crack_paths.append(pts)

    def draw_full(self, img, dy=0):
        return paste(img, self.wall, 0, dy)

    def draw_build(self, img, p):
        if p >= 1:
            return self.draw_full(img)
        for b in self.bricks:
            k = (p - b["delay"]) / 0.28
            if k <= 0:
                continue
            y = b["y"] - (1 - ease_out_bounce(k)) * (b["y"] + self.BH + 150)
            paste(img, self.sprites[b["s"]], b["x"], y)
        return img

    def draw_cracks(self, img, p, center):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx, cy = center
        for path in self.crack_paths:
            n = max(2, int(len(path) * clamp(p)))
            pts = [(cx + x, cy + y) for x, y in path[:n]]
            d.line(pts, fill=(20, 16, 14, 255), width=7, joint="curve")
            d.line(pts, fill=(255, 240, 210, 90), width=2)
        img.alpha_composite(layer)
        return img

    def draw_explode(self, img, p, center):
        T = p * 1.0
        cx, cy = center
        maxd = math.hypot(W, H)
        items = []
        for b in self.bricks:
            bx, by = b["x"] + self.BW / 2, b["y"] + self.BH / 2
            dx, dy = bx - cx, by - cy
            dist = math.hypot(dx, dy) or 1
            sp = (900 + 2200 * (1 - dist / maxd)) * b["jit"]
            x = bx + dx / dist * sp * T
            y = by + dy / dist * sp * T + 0.5 * 3200 * T * T
            s = 1 + b["vz"] * T * 1.6
            items.append((s, x, y, b))
        items.sort(key=lambda it: it[0])
        alpha = 1 - clamp((p - 0.55) / 0.45)
        for s, x, y, b in items:
            if alpha <= 0 or s > 6:
                continue
            spr = self.sprites[b["s"]]
            w, h = int(spr.width * s), int(spr.height * s)
            if x + w < 0 or x - w > W or y - h > H:
                continue
            piece = spr.resize((w, h), Image.BILINEAR).rotate(b["spin"] * T, expand=True, resample=Image.BILINEAR)
            if alpha < 1:
                piece.putalpha(piece.getchannel("A").point(lambda v: int(v * alpha)))
            paste(img, piece, x - piece.width / 2, y - piece.height / 2)
        return img


# ----------------------------------------------------------------- água
class Water:
    def __init__(self, seed=5):
        rnd = np.random.default_rng(seed)
        top, bot = np.array([125, 211, 252], float), np.array([12, 74, 160], float)
        k = np.linspace(0, 1, H)[:, None, None]
        col = top + (bot - top) * k
        arr = np.repeat(col, W, axis=1)
        arr = np.concatenate([arr, np.full((H, W, 1), 236.0)], 2)
        self.body = Image.fromarray(arr.astype(np.uint8), "RGBA")
        # textura de cachoeira: listras verticais que rolam para baixo
        small = rnd.random((48, 90))
        tex = Image.fromarray((small * 255).astype(np.uint8), "L").resize((W, H * 2), Image.BICUBIC)
        self.streaks = tex
        self.drops = [(rnd.random() * W, rnd.random() * H, rnd.uniform(1600, 2600), rnd.uniform(18, 60))
                      for _ in range(260)]
        self.foam = [(rnd.random() * W, rnd.uniform(-20, 40), rnd.uniform(30, 90), rnd.uniform(1, 4))
                     for _ in range(70)]
        self.bubbles = [(rnd.random() * W, rnd.random(), rnd.uniform(4, 14), rnd.uniform(0.3, 1.0))
                        for _ in range(60)]
        self.rain = [(rnd.random() * (W + 300), rnd.random() * H, rnd.uniform(1800, 2600), rnd.uniform(40, 90))
                     for _ in range(280)]

    def surface(self, level, t):
        pts = []
        for x in range(0, W + 30, 30):
            y = level + 22 * math.sin(x / 95 + t * 5.5) + 11 * math.sin(x / 41 - t * 8.3)
            pts.append((x, y))
        return pts

    def draw_level(self, img, level, t):
        """Água cobrindo tudo abaixo de `level` (onda na superfície)."""
        if level >= H + 40:
            return img
        pts = self.surface(level, t)
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        md.polygon(pts + [(W, H), (0, H)], fill=255)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(self.body, (0, 0), mask)
        d = ImageDraw.Draw(layer)
        d.line(pts, fill=(240, 250, 255, 230), width=8)
        for bx, by, r, sp in self.bubbles:
            y = level + 60 + ((by - t * sp * 0.6) % 1.0) * (H - level)
            if y < H:
                d.ellipse((bx - r, y - r, bx + r, y + r), outline=(230, 245, 255, 150), width=2)
        img.alpha_composite(layer)
        return img

    def draw_waterfall(self, img, t, band=(0.12, 0.88), top=0.0, bottom=0.86):
        x0, x1 = int(W * band[0]), int(W * band[1])
        y0, y1 = int(H * top), int(H * bottom)
        h = y1 - y0
        off = int((t * 1.3 * H) % H)
        st = self.streaks.crop((x0, H - off, x1, H - off + h))
        sheet = Image.new("RGBA", (x1 - x0, h), (186, 230, 253, 0))
        alpha = st.point(lambda v: int(70 + v * 0.55))
        edge = Image.linear_gradient("L").rotate(90).resize((x1 - x0, h))
        fade = ImageChops.multiply(edge, edge.transpose(Image.FLIP_LEFT_RIGHT)).point(lambda v: min(255, v * 4))
        sheet.putalpha(ImageChops.multiply(alpha, fade))
        img.alpha_composite(sheet, (x0, y0))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, v, ln in self.drops:
            if not (x0 <= x <= x1):
                continue
            yy = y0 + (y + v * t) % h
            d.line((x, yy, x, yy + ln), fill=(240, 250, 255, 150), width=3)
        # espuma e névoa no pé da cachoeira
        for fx, fy, r, sp in self.foam:
            if not (x0 - 60 <= fx <= x1 + 60):
                continue
            rr = r * (0.75 + 0.25 * math.sin(t * sp * 3 + fx))
            d.ellipse((fx - rr, y1 + fy - rr * 0.6, fx + rr, y1 + fy + rr * 0.6), fill=(245, 252, 255, 170))
        img.alpha_composite(layer)
        self.draw_level(img, y1 + 50, t)
        return img

    def draw_rain(self, img, t):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, v, ln in self.rain:
            yy = (y + v * t) % (H + 100) - 100
            xx = x - 0.25 * (yy + 100) - 150
            d.line((xx, yy, xx + ln * 0.25, yy + ln), fill=(200, 225, 255, 120), width=2)
            if yy > H - 140:
                r = (yy - (H - 140)) / 140 * 18
                d.ellipse((xx - r, H - 60 - r * 0.3, xx + r, H - 60 + r * 0.3), outline=(220, 235, 255, 110), width=2)
        img.alpha_composite(layer)
        return img


# ----------------------------------------------------------------- vídeo de fundo
class VideoReader:
    def __init__(self, path, fps):
        self.proc = subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-i", path, "-vf",
             f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.idx, self.last = -1, Image.new("RGB", (W, H))

    def get(self, idx):
        while self.idx < idx:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            self.last = Image.frombytes("RGB", (W, H), buf)
            self.idx += 1
        return self.last

    def close(self):
        self.proc.kill()


# ----------------------------------------------------------------- renderizador
class Renderer:
    def __init__(self, story, base_dir):
        self.story = story
        self.base = base_dir
        self.fps = int(story.get("fps", 30))
        pal = story.get("palette", {})
        self.bg = pal.get("bg", ["#0F172A", "#6D28D9"])
        self.text_color = hex_to_rgb(pal.get("text", "#FFFFFF"))
        self.accent = hex_to_rgb(pal.get("accent", "#FACC15"))
        self.depth = int(story.get("text_depth", 0))
        self.font_path = find_font(story.get("font"))
        self.fonts, self.grad_cache, self.media_cache, self.readers, self.end_cache = {}, {}, {}, {}, {}
        self.extra_fonts = {}
        rnd = random.Random(7)
        self.particles = [(rnd.random() * W, rnd.random() * H, rnd.uniform(6, 22), rnd.uniform(0.2, 0.8))
                          for _ in range(26)]
        self.confetti = [(rnd.random() * W, rnd.uniform(-1.2, 0), rnd.uniform(500, 900), rnd.uniform(14, 26),
                          rnd.uniform(4, 12), rnd.random() * 6.28,
                          rnd.choice([self.accent, (255, 255, 255), (34, 197, 94), (59, 130, 246), (239, 68, 68)]))
                         for _ in range(150)]
        self.scenes = story["scenes"]
        self.starts, acc = [], 0.0
        for s in self.scenes:
            self.starts.append(acc)
            acc += float(s.get("duration", 2.5))
        self.total = acc
        self._wall = self._water = None

    @property
    def wall(self):
        if self._wall is None:
            self._wall = BrickWall(self.story.get("brick_colors"))
        return self._wall

    @property
    def water(self):
        if self._water is None:
            self._water = Water()
        return self._water

    def path(self, p):
        return p if os.path.isabs(p) else os.path.join(self.base, p)

    def font(self, size):
        size = max(8, int(size))
        if size not in self.fonts:
            self.fonts[size] = ImageFont.truetype(self.font_path, size)
        return self.fonts[size]

    # ---------- fundo
    def background(self, scene, idx, lt, t):
        media = scene.get("media")
        if media:
            ext = os.path.splitext(media)[1].lower()
            if ext in (".mp4", ".mov", ".m4v", ".webm", ".mkv"):
                if idx not in self.readers:
                    self.readers[idx] = VideoReader(self.path(media), self.fps)
                img = self.readers[idx].get(int(lt * self.fps)).convert("RGBA")
            else:
                if media not in self.media_cache:
                    self.media_cache[media] = cover(Image.open(self.path(media)).convert("RGB"),
                                                    int(W * 1.15), int(H * 1.15))
                src = self.media_cache[media]
                dur = float(scene.get("duration", 2.5))
                z = 1.0 + 0.13 * ease_in_out(lt / dur)          # Ken Burns
                cw, ch = int(src.width / z / 1.0), int(src.height / z)
                cw, ch = min(cw, src.width), min(ch, src.height)
                x, y = (src.width - cw) // 2, (src.height - ch) // 2
                img = src.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR).convert("RGBA")
            dim = float(scene.get("media_dim", 0.4))
            shadow = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(dim * 255 * (0.6 + 0.4 * v / 255)))
            img.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, H), 0)] * 3, shadow)))
            return img
        colors = tuple(scene.get("bg", self.bg))
        if colors not in self.grad_cache:
            self.grad_cache[colors] = gradient(*colors[:2])
        g = self.grad_cache[colors]
        off = int((math.sin(t * 0.6) * 0.5 + 0.5) * (g.height - H))
        img = g.crop((0, off, W, off + H)).convert("RGBA")
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for (x, y, r, sp) in self.particles:
            yy = (y - t * 60 * sp) % H
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, 28))
        img.alpha_composite(layer)
        return img

    # ---------- texto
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
        while True:
            lines = [ln for grp in groups for ln in self.layout(grp, size, W - 2 * MARGIN)]
            if len(lines) * size * 1.2 < H * 0.5 or size <= 40:
                return size, lines
            size -= 6

    def draw_word(self, d, xy, w, font, color, alpha, depth):
        x, y = xy
        if depth:
            dark = shade(color, 0.35)
            for i in range(depth, 0, -1):
                d.text((x + i * 0.5, y + i), w, font=font, fill=dark + (alpha,))
        d.text((x, y), w, font=font, fill=color + (alpha,), stroke_width=4, stroke_fill=(0, 0, 0, alpha // 2))

    def text_layer(self, scene, alt, lt, dur):
        text = scene.get("text", "")
        anim = scene.get("anim", "words")
        if anim == "counter":
            c = scene.get("counter", {})
            v = c.get("from", 0) + (c.get("to", 0) - c.get("from", 0)) * ease_out_cubic(alt / max(0.4, dur * 0.55))
            dec = int(c.get("decimals", 0))
            num = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
            text = text.replace("{n}", f"{c.get('prefix', '')}{num}{c.get('suffix', '')}")
        highlight = {h.lower().strip(".,!?") for h in scene.get("highlight", [])}
        items = text.split("|") if anim == "list" else None
        words = text.replace("|", " ").split()
        groups = [it.split() for it in items] if items else [words]
        size, lines = self.fit_size(groups, int(scene.get("size", 100)))
        f = self.font(size)
        lh = int(size * 1.2)
        block_h = len(lines) * lh
        y0 = int(H * float(scene.get("y", 0.42))) - block_h // 2
        depth = int(scene.get("depth", self.depth))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        out_fade = 1.0 - ease_out_cubic((lt - (dur - 0.22)) / 0.22) if lt > dur - 0.22 and not scene.get("hold") else 1.0
        idx, n_words = 0, max(len(words), 1)
        per_word = min(0.28, max(0.08, (dur * 0.55) / n_words))
        bounds, acc = [], 0
        for it in items or []:
            bounds.append((acc, acc + len(it.split())))
            acc += len(it.split())
        for li, line in enumerate(lines):
            line_w = sum(f.getlength(w) for w in line) + f.getlength(" ") * (len(line) - 1)
            x, y = (W - line_w) / 2, y0 + li * lh
            for w in line:
                if anim == "words":
                    p = ease_out_back((alt - idx * per_word) / 0.25)
                elif anim == "list":
                    item_i = next(i for i, (a, b) in enumerate(bounds) if a <= idx < b)
                    p = ease_out_cubic((alt - item_i * (dur * 0.7 / len(items))) / 0.3)
                elif anim == "typewriter":
                    vis = alt * 22
                    before = sum(len(x2) + 1 for x2 in words[:idx])
                    p = 1.0 if vis > before + len(w) else (0.0 if vis < before else 0.6)
                elif anim in ("pop", "counter"):
                    p = ease_out_back(alt / 0.35)
                elif anim == "slide_up":
                    p = ease_out_cubic(alt / 0.45)
                elif anim == "3d":
                    p = 1.0 if alt > 0 else 0.0
                else:  # zoom
                    p = ease_out_cubic(alt / 0.5)
                p = max(p, 0)
                alpha = int(255 * min(p, 1) * out_fade)
                color = self.accent if w.lower().strip(".,!?:;") in highlight else self.text_color
                dy = int((1 - min(p, 1)) * 120) if anim in ("slide_up", "list") else (
                    int((1 - min(p, 1.2)) * 40) if anim == "words" else 0)
                if alpha > 0:
                    if anim in ("pop", "zoom", "words", "counter") and p < 1.0:
                        s = max(0.3, p if anim != "zoom" else 0.6 + 0.4 * p)
                        wf = self.font(size * s)
                        self.draw_word(d, (x + (f.getlength(w) - wf.getlength(w)) / 2, y + dy + (size - size * s) / 2),
                                       w, wf, color, alpha, int(depth * s))
                    else:
                        self.draw_word(d, (x, y + dy), w, f, color, alpha, depth)
                x += f.getlength(w) + f.getlength(" ")
                idx += 1
        sub = scene.get("subtitle")
        if sub:
            sf = self.font(max(54, int(size * 0.55)))
            p = ease_out_cubic((alt - 0.35) / 0.4)
            a = int(255 * clamp(p) * out_fade)
            sw = sf.getlength(sub)
            if sw > W - 2 * MARGIN:
                sf = self.font(sf.size * (W - 2 * MARGIN) / sw)
                sw = sf.getlength(sub)
            d.text(((W - sw) / 2, y0 + block_h + 40 + (1 - clamp(p)) * 40), sub, font=sf,
                   fill=(255, 255, 255, int(a * 0.9)), stroke_width=3, stroke_fill=(0, 0, 0, a // 2))
        if anim == "3d" and 0 < alt < 0.7:     # giro 3D no eixo horizontal
            ang = (1 - ease_out_back(alt / 0.7)) * math.radians(85)
            cy = y0 + block_h / 2
            fz = 1700.0

            def proj(px, py):
                yy = py - cy
                z = yy * math.sin(ang)
                k = fz / (fz + z)
                return (W / 2 + (px - W / 2) * k, cy + yy * math.cos(ang) * k)
            dst = [proj(0, 0), proj(W, 0), proj(W, H), proj(0, H)]
            coeffs = perspective_coeffs([(0, 0), (W, 0), (W, H), (0, H)], dst)
            layer = layer.transform((W, H), Image.PERSPECTIVE, coeffs, Image.BILINEAR)
        return layer

    # ---------- efeitos
    def shine(self, text_layer, alt):
        p = (alt - 0.6) / 0.8
        if not 0 < p < 1:
            return None
        band = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(band)
        cx = -400 + p * (W + 800)
        for wdt, a in ((220, 60), (130, 120), (60, 200)):
            d.polygon([(cx - wdt, 0), (cx + wdt, 0), (cx + wdt - 500, H), (cx - wdt - 500, H)], fill=a)
        mask = ImageChops.multiply(band, text_layer.getchannel("A"))
        out = Image.new("RGBA", (W, H), (255, 255, 255, 0))
        out.putalpha(mask)
        return out

    def draw_confetti(self, img, alt):
        d = ImageDraw.Draw(img)
        for x, y0, v, w, h, ph, col in self.confetti:
            y = (y0 * H) + v * alt
            if y < -40 or y > H + 40:
                continue
            xx = x + 40 * math.sin(alt * 3 + ph)
            ww = w * abs(math.cos(alt * 6 + ph))
            d.rectangle((xx - ww / 2, y, xx + ww / 2 + 1, y + h), fill=col + (255,))
        return img

    def draw_overlay(self, img, scene, alt):
        ov = scene.get("overlay")
        if not ov:
            return img
        key = ("ov", ov["path"], ov.get("scale", 0.5))
        if key not in self.media_cache:
            o = Image.open(self.path(ov["path"])).convert("RGBA")
            s = W * float(ov.get("scale", 0.5)) / o.width
            self.media_cache[key] = o.resize((int(o.width * s), int(o.height * s)), Image.LANCZOS)
        o = self.media_cache[key]
        p = ease_out_back((alt - float(ov.get("delay", 0.2))) / 0.5)
        if p <= 0:
            return img
        o2 = o.resize((max(1, int(o.width * p)), max(1, int(o.height * p))), Image.BILINEAR) if p != 1 else o
        px, py = ov.get("pos", [0.5, 0.78])
        x, y = int(W * px - o2.width / 2), int(H * py - o2.height / 2)
        paste(img, o2, x, y)
        return img

    # ---------- checklist animada
    def serif_italic(self, size):
        """Serifa itálica do rodapé da checklist (estilo Playfair Display Italic)."""
        key = ("serif_italic", size)
        if key not in self.extra_fonts:
            path = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
            self.extra_fonts[key] = (ImageFont.truetype(path, size) if os.path.exists(path)
                                     else self.font(size))
        return self.extra_fonts[key]

    def draw_checklist(self, img, scene, lt):
        """Cartão de checklist animada (estilo vídeo de referência Anderson Sá, 08/12/2026).

        Cena com `"checklist": {"title": ..., "items": [...], "per_item": 1.0,
        "footer": ..., "note": ..., "note_highlight": [...]}`. Cada item é marcado
        um por vez (um "ding" por marcação, ver sfx_events); o item marcado ganha
        destaque branco e o contador `NN/TT` avança. O rodapé só aparece quando
        todos os itens estão marcados. Geometria em 1080x1920, medida do vídeo de
        referência (720x1280, escala x1.5).
        """
        cfg = scene["checklist"]
        items = list(cfg.get("items", []))
        total = len(items)
        if total == 0:
            return img
        per_item = float(cfg.get("per_item", 1.0))
        checked = max(0, min(total, int(lt // per_item))) if lt >= 0 else 0
        hi = checked - 1  # último item marcado (destaque branco)
        x0, x1 = 42, W - 42
        row_h, head_h = 100, 150
        foot_h = 78 if cfg.get("footer") else 0
        y0 = 465
        y1 = y0 + head_h + total * row_h + foot_h + 30
        # borda dourada deslocada (só aparece na direita e embaixo, como no original)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle((x0 + 10, y0 + 10, x1 + 10, y1 + 10), radius=36,
                            fill=hex_to_rgb(CHECK_GOLD) + (255,))
        d.rounded_rectangle((x0, y0, x1, y1), radius=36, fill=hex_to_rgb(CHECK_CARD) + (255,))
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        # título + contador
        tf = self.font(54)
        d.text((x0 + 48, y0 + 38), str(cfg.get("title", "")).upper(), font=tf,
               fill=hex_to_rgb(CHECK_GOLD) + (255,))
        counter = f"{checked:02d}/{total:02d}"
        cf = self.font(48)
        d.text((x1 - 48 - cf.getlength(counter), y0 + 42), counter, font=cf,
               fill=hex_to_rgb(CHECK_GRAY) + (255,))
        d.line((x0 + 48, y0 + 118, x1 - 48, y0 + 118), fill=(255, 255, 255, 40), width=2)
        # itens
        for i, item in enumerate(items):
            ry = y0 + head_h + i * row_h
            done = i < checked
            if i == hi:
                d.rounded_rectangle((x0 + 24, ry, x1 - 24, ry + 88), radius=22,
                                    fill=(255, 255, 255, 255))
            bx, by, bs = x0 + 48, ry + 17, 54
            if done:
                d.rounded_rectangle((bx, by, bx + bs, by + bs), radius=14,
                                    fill=hex_to_rgb(CHECK_GREEN) + (255,))
                # check desenhado (não depende de glifo da fonte)
                d.line((bx + 12, by + 28, bx + 24, by + 40, bx + 44, by + 16),
                       fill=(0, 0, 0, 255), width=6, joint="curve")
            else:
                d.rounded_rectangle((bx, by, bx + bs, by + bs), radius=14,
                                    outline=hex_to_rgb(CHECK_GRAY) + (255,), width=4)
            size = 46
            while size > 28:
                f = self.font(size)
                if f.getlength(item) <= x1 - (x0 + 130) - 48:
                    break
                size -= 2
            color = (0, 0, 0) if i == hi else ((255, 255, 255) if done else hex_to_rgb(CHECK_GRAY))
            d.text((x0 + 130, ry + (88 - size) / 2 - 4), item, font=self.font(size),
                   fill=color + (255,))
        # rodapé (só quando todos marcados)
        if cfg.get("footer") and checked >= total:
            ff = self.serif_italic(44)
            ft = str(cfg["footer"])
            d.text(((W - ff.getlength(ft)) / 2, y1 - 72), ft, font=ff,
                   fill=hex_to_rgb(CHECK_GREEN) + (255,))
        # pílula abaixo do cartão
        note = cfg.get("note")
        if note:
            words = note.split()
            hl = {w.lower().strip(".,!?") for w in cfg.get("note_highlight", [])}
            nf = self.font(44)
            widths = [nf.getlength(w) for w in words]
            tw = sum(widths) + nf.getlength(" ") * (len(words) - 1)
            px0, py0 = (W - tw - 96) / 2, y1 + 48
            d.rounded_rectangle((px0, py0, px0 + tw + 96, py0 + 84), radius=42,
                                fill=(255, 255, 255, 255))
            x = px0 + 48
            for w, ww in zip(words, widths):
                col = hex_to_rgb(CHECK_BLUE) if w.lower().strip(".,!?") in hl else (0, 0, 0)
                d.text((x, py0 + 16), w, font=nf, fill=col + (255,))
                x += ww + nf.getlength(" ")
        return img

    # ---------- cena completa
    def render_scene(self, i, lt, t):
        scene = self.scenes[i]
        dur = float(scene.get("duration", 2.5))
        tr = scene.get("transition", "cut")
        td = float(scene.get("transition_duration", TRANSITION_DEFAULT.get(tr, 0))) if i > 0 or tr != "cut" else 0
        alt = lt - td * REVEAL.get(tr, 0)
        fx = scene.get("fx", [])
        img = self.background(scene, i, lt, t)
        if "bricks_build" in fx:
            bp = clamp(lt / float(scene.get("build_time", 1.6)))
            self.wall.draw_build(img, bp)
            if bp >= 1:
                img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 70)))
            alt = lt - float(scene.get("build_time", 1.6)) * 0.85
        if "waterfall" in fx:
            self.water.draw_waterfall(img, t, tuple(scene.get("band", (0.12, 0.88))))
        if "rain" in fx:
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 20, 50)))
            self.water.draw_rain(img, t)
        if scene.get("checklist"):
            self.draw_checklist(img, scene, lt)
        img = self.draw_overlay(img, scene, alt)
        tl = self.text_layer(scene, alt, lt, dur)
        img.alpha_composite(tl)
        if "shine" in fx:
            s = self.shine(tl, alt)
            if s:
                img.alpha_composite(s)
        if "confetti" in fx:
            self.draw_confetti(img, max(0, alt))
        if "shake" in fx and 0 <= alt < 0.4:
            k = (1 - alt / 0.4) * 22
            img = ImageChops.offset(img, int(math.sin(alt * 90) * k), int(math.cos(alt * 70) * k))
        return img

    def scene_end(self, i):
        if i not in self.end_cache:
            dur = float(self.scenes[i].get("duration", 2.5))
            sc = dict(self.scenes[i])
            sc["hold"] = True
            saved, self.scenes[i] = self.scenes[i], sc
            self.end_cache[i] = self.render_scene(i, dur - 0.25, self.starts[i] + dur - 0.25)
            self.scenes[i] = saved
        return self.end_cache[i]

    def transition(self, i, lt, t, cur):
        scene = self.scenes[i]
        tr = scene.get("transition", "cut")
        td = float(scene.get("transition_duration", TRANSITION_DEFAULT.get(tr, 0)))
        if tr == "cut" or td <= 0 or lt >= td:
            return cur
        p = lt / td
        prev = self.scene_end(i - 1).copy() if i > 0 else Image.new("RGBA", (W, H), (0, 0, 0, 255))
        if tr == "fade":
            return Image.blend(prev, cur, ease_in_out(p))
        if tr == "slide":
            e = ease_in_out(p)
            out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            paste(out, prev, 0, -int(e * H))
            paste(out, cur, 0, int((1 - e) * H))
            return out
        if tr == "zoom":
            e = ease_in_out(p)
            s1, s2 = 1 + 0.5 * e, 1.25 - 0.25 * e
            a = prev.resize((int(W * s1), int(H * s1)), Image.BILINEAR)
            a = a.crop(((a.width - W) // 2, (a.height - H) // 2, (a.width - W) // 2 + W, (a.height - H) // 2 + H))
            b = cur.resize((int(W * s2), int(H * s2)), Image.BILINEAR)
            base = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
            return Image.blend(a, base, e)
        if tr == "flash":
            base = prev if p < 0.4 else cur
            a = 1 - abs(p - 0.4) / 0.6 if p > 0.4 else p / 0.4
            base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * clamp(a)))))
            return base
        if tr == "glitch":
            base = np.array(prev if p < 0.5 else cur)
            k = 1 - abs(p - 0.5) * 2
            rnd = random.Random(int(t * 1000))
            for _ in range(14):
                y = rnd.randrange(0, H - 40)
                h = rnd.randrange(10, 140)
                base[y:y + h] = np.roll(base[y:y + h], int(rnd.uniform(-1, 1) * 160 * k), axis=1)
            sh = int(24 * k)
            base[..., 0] = np.roll(base[..., 0], sh, axis=1)
            base[..., 2] = np.roll(base[..., 2], -sh, axis=1)
            return Image.fromarray(base, "RGBA")
        if tr == "wall_break":
            center = (W / 2, H * 0.42)
            if p < 0.25:
                out = prev
                dy = int(-(1 - ease_out_bounce(p / 0.25)) * H)
                self.wall.draw_full(out, dy)
                return out
            if p < 0.42:
                out = prev
                self.wall.draw_full(out)
                self.wall.draw_cracks(out, (p - 0.25) / 0.17, center)
                k = 16 * (1 - (p - 0.25) / 0.17)
                return ImageChops.offset(out, int(math.sin(p * 200) * k), int(math.cos(p * 170) * k))
            out = cur
            self.wall.draw_explode(out, (p - 0.42) / 0.58, center)
            k = 26 * clamp(1 - (p - 0.42) / 0.2)
            return ImageChops.offset(out, int(math.sin(p * 230) * k), int(math.cos(p * 190) * k)) if k > 0 else out
        if tr == "water":
            if p < 0.5:
                level = H + 40 - ease_in_out(p / 0.5) * (H + 160)
                return self.water.draw_level(prev, level, t)
            level = -120 + ease_in_out((p - 0.5) / 0.5) * (H + 200)
            return self.water.draw_level(cur, level, t)
        return cur

    def frame(self, t):
        i = len(self.scenes) - 1
        for k, st in enumerate(self.starts):
            if t < st + float(self.scenes[k].get("duration", 2.5)):
                i = k
                break
        lt = t - self.starts[i]
        img = self.render_scene(i, lt, t)
        img = self.transition(i, lt, t, img)
        d = ImageDraw.Draw(img)
        if self.story.get("progress_bar", True):
            d.rectangle((0, 0, int(W * clamp(t / self.total)), 12), fill=self.accent + (255,))
        handle = self.story.get("handle")
        if handle:
            hf = self.font(40)
            d.text(((W - hf.getlength(handle)) / 2, H - 170), handle, font=hf, fill=(255, 255, 255, 220),
                   stroke_width=3, stroke_fill=(0, 0, 0, 140))
        return img.convert("RGB")

    def close(self):
        for r in self.readers.values():
            r.close()

    # ---------- efeitos sonoros sintetizados
    def sfx_events(self):
        ev = []
        for i, sc in enumerate(self.scenes):
            st = self.starts[i]
            tr = sc.get("transition", "cut")
            td = float(sc.get("transition_duration", TRANSITION_DEFAULT.get(tr, 0)))
            if tr in ("slide", "zoom", "fade", "flash", "glitch") and (i > 0):
                ev.append(("whoosh", st, 0.5))
            if tr == "wall_break":
                ev += [("impact", st + td * 0.25, 0.7), ("crash", st + td * 0.42, 1.2)]
            if tr == "water":
                ev.append(("water", st, td))
            fx = sc.get("fx", [])
            dur = float(sc.get("duration", 2.5))
            if "waterfall" in fx or "rain" in fx:
                ev.append(("water", st, dur))
            if "bricks_build" in fx:
                bt = float(sc.get("build_time", 1.6))
                ev += [("thud", st + bt * k, 0.3) for k in (0.25, 0.45, 0.65, 0.85)]
            if "confetti" in fx:
                ev.append(("ding", st + 0.1, 0.8))
            if "shake" in fx:
                ev.append(("impact", st, 0.7))
            if sc.get("checklist"):
                cl = sc["checklist"]
                pi = float(cl.get("per_item", 1.0))
                for k in range(len(cl.get("items", []))):
                    ev.append(("ding", st + (k + 1) * pi, 0.3))
        return ev


SFX = {
    "whoosh": "anoisesrc=d={d}:c=pink:a=0.6,highpass=f=500,lowpass=f=4000,afade=t=in:d={h},afade=t=out:st={h}:d={h},volume=0.7",
    "impact": "anoisesrc=d={d}:c=brown:a=1,lowpass=f=160,afade=t=out:st=0.03:d={d},volume=4",
    "crash": "anoisesrc=d={d}:c=white:a=0.7,bandpass=f=1800:w=2500,afade=t=out:st=0.05:d={d},volume=1.4",
    "thud": "anoisesrc=d={d}:c=brown:a=1,lowpass=f=220,afade=t=out:st=0.01:d={d},volume=2.5",
    "water": "anoisesrc=d={d}:c=pink:a=0.5,bandpass=f=1400:w=2200,afade=t=in:d=0.3,afade=t=out:st={o}:d=0.4,volume=0.45",
    "ding": "sine=f=1318:d={d},afade=t=out:st=0.02:d={d},volume=0.35",
}


def build_audio_args(r, story):
    music = story.get("music")
    inputs, chains, labels = [], [], []
    chains.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{r.total:.3f}[base]")
    labels.append("[base]")
    if music:
        mp = r.path(music)
        if not os.path.exists(mp):
            die(f"música não encontrada: {mp}")
        inputs += ["-stream_loop", "-1", "-i", mp]
        vol = story.get("music_volume", 0.6)
        chains.append(f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol},atrim=0:{r.total:.3f},"
                      f"afade=t=out:st={max(0, r.total - 1.5):.3f}:d=1.5[mus]")
        labels.append("[mus]")
    if story.get("sfx", True):
        for k, (kind, at, d) in enumerate(r.sfx_events()):
            src = SFX[kind].format(d=f"{d:.3f}", h=f"{d / 2:.3f}", o=f"{max(0, d - 0.4):.3f}")
            ms = int(max(0, at) * 1000)
            chains.append(f"{src},aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms}[s{k}]")
            labels.append(f"[s{k}]")
    chains.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
                  "alimiter=limit=0.9,loudnorm=I=-14:TP=-1.5[a]")
    return inputs, ";".join(chains)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--preview-frame", nargs=2, metavar=("SEGUNDO", "PNG"))
    ap.add_argument("--contact-sheet", metavar="PNG", help="Folha com quadros-chave de cada cena para conferência")
    args = ap.parse_args()

    with open(args.storyboard, encoding="utf-8") as fh:
        story = json.load(fh)
    if not story.get("scenes"):
        die("roteiro sem 'scenes'")
    r = Renderer(story, os.path.dirname(os.path.abspath(args.storyboard)))

    if args.preview_frame:
        r.frame(float(args.preview_frame[0])).save(args.preview_frame[1])
        print(f"OK -> {args.preview_frame[1]}")
        return
    if args.contact_sheet:
        times = []
        for i, sc in enumerate(r.scenes):
            d = float(sc.get("duration", 2.5))
            tr = sc.get("transition", "cut")
            td = float(sc.get("transition_duration", TRANSITION_DEFAULT.get(tr, 0)))
            if tr != "cut":
                times.append(r.starts[i] + td * 0.33)
            times.append(r.starts[i] + d - 0.35)
        thumbs = [r.frame(t).resize((216, 384)) for t in times]
        cols = min(6, len(thumbs))
        rows = math.ceil(len(thumbs) / cols)
        sheet = Image.new("RGB", (cols * 216, rows * 384), "black")
        for k, th in enumerate(thumbs):
            sheet.paste(th, ((k % cols) * 216, (k // cols) * 384))
        sheet.save(args.contact_sheet)
        print(f"OK -> {args.contact_sheet} ({len(thumbs)} quadros)")
        return

    require("ffmpeg")
    a_inputs, a_graph = build_audio_args(r, story)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(r.fps), "-i", "-",
           *a_inputs, "-filter_complex", a_graph, "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k",
           "-t", f"{r.total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.output]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(r.total * r.fps))
    try:
        for i in range(n):
            proc.stdin.write(r.frame(i / r.fps).tobytes())
            if i % r.fps == 0:
                print(f"\rrenderizando {i}/{n} quadros", end="", file=sys.stderr)
        proc.stdin.close()
    finally:
        r.close()
    if proc.wait() != 0:
        die("ffmpeg falhou")
    print(f"\nOK -> {args.output} ({r.total:.1f}s)")


if __name__ == "__main__":
    main()
