#!/usr/bin/env python3
"""Reels explicativos estilo "notícia em camadas": imagem de fundo com zoom, título com marca-texto,
etiquetas de fonte, carimbos, recortes de pessoas, citações, fluxogramas, linha do tempo, contadores
odômetro, gráficos, placar, tela dividida, chat, checklist, caixa de comentário digitando,
legendas palavra-a-palavra e efeitos sonoros automáticos.

Uso:
  python3 explainer.py roteiro.json -o reel.mp4
  python3 explainer.py roteiro.json -o x --contact-sheet folha.png
  python3 explainer.py roteiro.json -o x --preview-frame 3.2 quadro.png

Formato do roteiro: veja references/explainer.md e examples/explainer/*.json
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import die, find_font, hex_to_rgb, probe, require  # noqa: E402
from animate import (VideoReader, clamp, cover, ease_in_out, ease_out_back,  # noqa: E402
                     ease_out_cubic, paste)

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps  # noqa: E402
import numpy as np  # noqa: E402

W, H = 1080, 1920

MARCA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "marca")

THEME = {"bg": "#0B0F17", "panel": "#161C28", "text": "#FFFFFF", "accent": "#D2E635",
         "alert": "#E23B2A", "muted": "#94A3B8", "ink": "#0B0F17"}


def rgba(c, a=255):
    return hex_to_rgb(c) + (a,) if isinstance(c, str) else tuple(c[:3]) + (a,)


# =================================================================== contexto
class Ctx:
    def __init__(self, story, base):
        self.story, self.base = story, base
        self.fps = int(story.get("fps", 30))
        th = dict(THEME)
        theme = story.get("theme", {})
        if isinstance(theme, str):          # "theme": "aldo" -> marca/tema.json (identidade visual salva)
            with open(os.path.join(MARCA_DIR, "tema.json"), encoding="utf-8") as fh:
                theme = json.load(fh)
        elif theme.get("preset"):
            with open(os.path.join(MARCA_DIR, "tema.json"), encoding="utf-8") as fh:
                theme = {**json.load(fh), **theme}
        th.update(theme)
        self.th = th
        self.font_head = find_font(self.path(th["font"]) if "/" in th.get("font", "") else th.get("font", "Inter:style=Black"))
        self.font_body = find_font(self.path(th["font_body"]) if "/" in th.get("font_body", "")
                                   else th.get("font_body", "Inter:style=Bold"))
        self._fonts, self.cache, self.readers = {}, {}, []

    def c(self, name, a=255):
        return rgba(self.th.get(name, name), a)

    def font(self, size, kind="head"):
        key = (kind, int(size))
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(self.font_head if kind == "head" else self.font_body, max(8, int(size)))
        return self._fonts[key]

    def path(self, p):
        if p.startswith("marca:"):         # arquivos da identidade visual guardados na skill
            return os.path.join(MARCA_DIR, p[6:])
        return p if os.path.isabs(p) else os.path.join(self.base, p)

    def image(self, p):
        key = ("img", p)
        if key not in self.cache:
            self.cache[key] = Image.open(self.path(p)).convert("RGBA")
        return self.cache[key]


def wrap(font, text, max_w):
    text = no_emoji(text)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if cur and font.getlength(t) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def shadowed(img, radius=18, offset=(0, 14), alpha=150):
    pad = radius * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    sh.paste(Image.new("RGBA", img.size, (0, 0, 0, 255)), (pad + offset[0], pad + offset[1]), a)
    sh = sh.filter(ImageFilter.GaussianBlur(radius))
    sh.alpha_composite(img, (pad, pad))
    return sh


def rounded_mask(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")


def no_emoji(t):
    """As fontes de texto não têm emoji: remove para não aparecer quadrado (use emoji só na legenda do post)."""
    return re.sub(r"\s{2,}", " ", EMOJI.sub("", t)).strip()


def strip_word(w):
    return re.sub(r"[^\wÀ-ÿ%$]", "", w.lower())


# =================================================================== elementos
def el_title(ctx, el, et):
    """Título em caixa alta; palavras de `highlight` ganham marca-texto animado."""
    size = int(el.get("size", 82))
    f = ctx.font(size)
    text = el["text"].upper() if el.get("upper", True) else el["text"]
    maxw = W * float(el.get("w", 0.86))
    lines = wrap(f, text, maxw)
    hl = {strip_word(h) for h in el.get("highlight", [])}
    lh = int(size * 1.18)
    img = Image.new("RGBA", (W, lh * len(lines) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    marker = ctx.c(el.get("marker", "accent"))
    mp = ease_out_cubic((et - 0.25) / 0.3)
    idx_total = 0
    pad = 14
    for li, line in enumerate(lines):
        words = line.split()
        lw = f.getlength(line) + sum(2 * pad for w in words if strip_word(w) in hl)
        x = (W - lw) / 2
        y = 10 + li * lh
        for w in words:
            ww = f.getlength(w)
            is_hl = strip_word(w) in hl
            if is_hl:
                x += pad
            if is_hl and mp > 0:
                d.rounded_rectangle((x - 12, y + size * 0.08, x - 12 + (ww + 24) * mp, y + size * 1.08), 10, fill=marker)
            color = ctx.c(el.get("marker_text", "ink")) if is_hl and mp > 0.5 else ctx.c(el.get("color", "text"))
            d.text((x, y), w, font=f, fill=color,
                   stroke_width=0 if is_hl and mp > 0.5 else int(el.get("stroke", 5)), stroke_fill=(0, 0, 0, 200))
            x += ww + f.getlength(" ") + (pad if is_hl else 0)
            idx_total += 1
    return img


def el_text(ctx, el, et):
    size = int(el.get("size", 52))
    f = ctx.font(size, el.get("font", "body"))
    lines = wrap(f, el["text"], W * float(el.get("w", 0.84)))  # wrap() já remove emoji
    lh = int(size * 1.25)
    img = Image.new("RGBA", (W, lh * len(lines) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    left = len(" ".join(lines)) if not el.get("typing") else int(et * float(el.get("cps", 22)))
    for i, line in enumerate(lines):
        x0 = (W - f.getlength(line)) / 2
        shown = line[:max(0, left)]
        left -= len(line) + 1
        d.text((x0, 6 + i * lh), shown, font=f, fill=ctx.c(el.get("color", "text")),
               stroke_width=int(el.get("stroke", 4)), stroke_fill=(0, 0, 0, 200))
        if el.get("typing") and 0 <= left + len(line) + 1 <= len(line) and int(et * 3) % 2 == 0:
            cx = x0 + f.getlength(shown) + 4
            d.rectangle((cx, 10 + i * lh, cx + 6, 6 + i * lh + size), fill=ctx.c("accent"))
    return img


def el_pill(ctx, el, et):
    size = int(el.get("size", 34))
    f = ctx.font(size, "body")
    t = no_emoji(el["text"].upper() if el.get("upper", True) else el["text"])
    tw = f.getlength(t)
    pad = int(size * 0.7)
    w, h = int(tw + pad * 2 + (size if el.get("dot", True) else 0)), int(size * 1.9)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=ctx.c(el.get("bg", "panel"), 235),
                        outline=ctx.c(el.get("border", "muted"), 120), width=2)
    x = pad
    if el.get("dot", True):
        d.ellipse((x, h / 2 - size * 0.22, x + size * 0.44, h / 2 + size * 0.22), fill=ctx.c(el.get("color", "accent")))
        x += size
    d.text((x, (h - size) / 2 - size * 0.08), t, font=f, fill=ctx.c("text"))
    return img


def el_stamp(ctx, el, et):
    key = ("stamp", el["text"], el.get("color", "alert"))
    if key not in ctx.cache:
        size = int(el.get("size", 96))
        f = ctx.font(size)
        t = el["text"].upper()
        tw = f.getlength(t)
        w, h = int(tw + size * 0.9), int(size * 1.7)
        col = ctx.c(el.get("color", "alert"))
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((4, 4, w - 5, h - 5), 14, outline=col, width=10)
        d.rounded_rectangle((20, 20, w - 21, h - 21), 8, outline=col, width=4)
        d.text(((w - tw) / 2, (h - size) / 2 - size * 0.1), t, font=f, fill=col)
        rnd = np.random.default_rng(len(t))
        a = np.array(img)
        holes = rnd.random(a.shape[:2]) < 0.12          # textura gasta de carimbo
        a[..., 3] = np.where(holes, a[..., 3] // 3, a[..., 3])
        img = Image.fromarray(a).rotate(float(el.get("angle", -12)), expand=True, resample=Image.BICUBIC)
        ctx.cache[key] = img
    return ctx.cache[key]


def el_image(ctx, el, et):
    style = el.get("style", "card")
    wpx = int(W * float(el.get("w", 0.8)))
    src = ctx.image(el["src"])
    key = ("image", el["src"], style, wpx, el.get("h"))
    if style == "cutout":
        if key not in ctx.cache:
            s = wpx / src.width
            im = src.resize((wpx, int(src.height * s)), Image.LANCZOS)
            pad = 24
            canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
            canvas.alpha_composite(im, (pad, pad))
            border = canvas.getchannel("A").filter(ImageFilter.MaxFilter(19))
            sticker = Image.new("RGBA", canvas.size, (255, 255, 255, 0))
            sticker.putalpha(border)
            sticker.alpha_composite(canvas)
            ctx.cache[key] = shadowed(sticker, 14, (0, 10), 140)
        return ctx.cache[key]
    hpx = int(H * float(el["h"])) if el.get("h") else int(wpx * src.height / src.width)
    z = 1.0 + 0.08 * clamp(et / max(1.0, float(el.get("kb_time", 4))))  # zoom lento dentro do quadro
    big = cover(src.convert("RGB"), int(wpx * z), int(hpx * z))
    x, y = (big.width - wpx) // 2, (big.height - hpx) // 2
    im = big.crop((x, y, x + wpx, y + hpx)).convert("RGBA")
    return decorate(ctx, im, style, el, et)


def el_text(ctx, el, et):
    size = int(el.get("size", 52))
    f = ctx.font(size, el.get("font", "body"))
    lines = wrap(f, el["text"], W * float(el.get("w", 0.84)))  # wrap() já remove emoji
    lh = int(size * 1.25)
    img = Image.new("RGBA", (W, lh * len(lines) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    left = len(" ".join(lines)) if not el.get("typing") else int(et * float(el.get("cps", 22)))
    for i, line in enumerate(lines):
        x0 = (W - f.getlength(line)) / 2
        shown = line[:max(0, left)]
        left -= len(line) + 1
        d.text((x0, 6 + i * lh), shown, font=f, fill=ctx.c(el.get("color", "text")),
               stroke_width=int(el.get("stroke", 4)), stroke_fill=(0, 0, 0, 200))
        if el.get("typing") and 0 <= left + len(line) + 1 <= len(line) and int(et * 3) % 2 == 0:
            cx = x0 + f.getlength(shown) + 4
            d.rectangle((cx, 10 + i * lh, cx + 6, 6 + i * lh + size), fill=ctx.c("accent"))
    return img


def el_pill(ctx, el, et):
    size = int(el.get("size", 34))
    f = ctx.font(size, "body")
    t = no_emoji(el["text"].upper() if el.get("upper", True) else el["text"])
    tw = f.getlength(t)
    pad = int(size * 0.7)
    w, h = int(tw + pad * 2 + (size if el.get("dot", True) else 0)), int(size * 1.9)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=ctx.c(el.get("bg", "panel"), 235),
                        outline=ctx.c(el.get("border", "muted"), 120), width=2)
    x = pad
    if el.get("dot", True):
        d.ellipse((x, h / 2 - size * 0.22, x + size * 0.44, h / 2 + size * 0.22), fill=ctx.c(el.get("color", "accent")))
        x += size
    d.text((x, (h - size) / 2 - size * 0.08), t, font=f, fill=ctx.c("text"))
    return img


def el_stamp(ctx, el, et):
    key = ("stamp", el["text"], el.get("color", "alert"))
    if key not in ctx.cache:
        size = int(el.get("size", 96))
        f = ctx.font(size)
        t = el["text"].upper()
        tw = f.getlength(t)
        w, h = int(tw + size * 0.9), int(size * 1.7)
        col = ctx.c(el.get("color", "alert"))
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((4, 4, w - 5, h - 5), 14, outline=col, width=10)
        d.rounded_rectangle((20, 20, w - 21, h - 21), 8, outline=col, width=4)
        d.text(((w - tw) / 2, (h - size) / 2 - size * 0.1), t, font=f, fill=col)
        rnd = np.random.default_rng(len(t))
        a = np.array(img)
        holes = rnd.random(a.shape[:2]) < 0.12          # textura gasta de carimbo
        a[..., 3] = np.where(holes, a[..., 3] // 3, a[..., 3])
        img = Image.fromarray(a).rotate(float(el.get("angle", -12)), expand=True, resample=Image.BICUBIC)
        ctx.cache[key] = img
    return ctx.cache[key]


def el_image(ctx, el, et):
    style = el.get("style", "card")
    wpx = int(W * float(el.get("w", 0.8)))
    src = ctx.image(el["src"])
    key = ("image", el["src"], style, wpx, el.get("h"))
    if style == "cutout":
        if key not in ctx.cache:
            s = wpx / src.width
            im = src.resize((wpx, int(src.height * s)), Image.LANCZOS)
            pad = 24
            canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
            canvas.alpha_composite(im, (pad, pad))
            border = canvas.getchannel("A").filter(ImageFilter.MaxFilter(19))
            sticker = Image.new("RGBA", canvas.size, (255, 255, 255, 0))
            sticker.putalpha(border)
            sticker.alpha_composite(canvas)
            ctx.cache[key] = shadowed(sticker, 14, (0, 10), 140)
        return ctx.cache[key]
    hpx = int(H * float(el["h"])) if el.get("h") else int(wpx * src.height / src.width)
    z = 1.0 + 0.08 * clamp(et / max(1.0, float(el.get("kb_time", 4))))  # zoom lento dentro do quadro
    big = cover(src.convert("RGB"), int(wpx * z), int(hpx * z))
    x, y = (big.width - wpx) // 2, (big.height - hpx) // 2
    im = big.crop((x, y, x + wpx, y + hpx)).convert("RGBA")
    r = 0 if style == "full" else int(el.get("radius", 30))
    if style == "circle":
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, im.width - 1, im.height - 1), fill=255)
    else:
        m = rounded_mask(im.size, r)
    im.putalpha(m)
    if style in ("card", "circle", "polaroid"):
        bw = 8 if style != "polaroid" else 22
        frame = Image.new("RGBA", (im.width + bw * 2, im.height + bw * 2 + (70 if style == "polaroid" else 0)), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)
        if style == "circle":
            d.ellipse((0, 0, frame.width - 1, frame.height - 1), fill=ctx.c(el.get("border", "text")))
        else:
            d.rounded_rectangle((0, 0, frame.width - 1, frame.height - 1), r + bw, fill=ctx.c(el.get("border", "text")))
        frame.alpha_composite(im, (bw, bw))
        if style == "polaroid" and el.get("label"):
            f = ctx.font(40, "body")
            d.text(((frame.width - f.getlength(el["label"])) / 2, im.height + bw + 12), el["label"], font=f, fill=(20, 20, 20, 255))
        im = frame
    out = shadowed(im, 16, (0, 12), 150) if style != "full" else im
    if el.get("label") and style != "polaroid":
        f = ctx.font(38, "body")
        tag = el_pill(ctx, {"text": el["label"], "size": 32}, et)
        canvas = Image.new("RGBA", (max(out.width, tag.width), out.height + tag.height // 2), (0, 0, 0, 0))
        canvas.alpha_composite(out, ((canvas.width - out.width) // 2, 0))
        canvas.alpha_composite(tag, ((canvas.width - tag.width) // 2, out.height - tag.height // 2 - 30))
        out = canvas
    return out


def el_counter(ctx, el, et):
    """Contador estilo odômetro: cada dígito rola como um cilindro."""
    size = int(el.get("size", 150))
    f = ctx.font(size)
    dur = float(el.get("dur", 1.4))
    v0, v1 = float(el.get("from", 0)), float(el.get("to", 100))
    v = v0 + (v1 - v0) * ease_out_cubic(et / dur)
    final = f"{int(round(v1)):,}".replace(",", ".")
    prefix, suffix = el.get("prefix", ""), el.get("suffix", "")
    dw = f.getlength("0")
    sep_w = f.getlength(".")
    pw, sw = f.getlength(prefix), f.getlength(suffix)
    total_w = pw + sw + sum(dw if ch.isdigit() else sep_w for ch in final)
    hgt = int(size * 1.3)
    img = Image.new("RGBA", (int(total_w + 40), hgt), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = ctx.c(el.get("color", "accent"))
    x = 20
    if prefix:
        d.text((x, 0), prefix, font=f, fill=col)
        x += pw
    n_digits = sum(ch.isdigit() for ch in final)
    k = n_digits - 1
    for ch in final:
        if not ch.isdigit():
            d.text((x, 0), ch, font=f, fill=col)
            x += sep_w
            continue
        place = 10 ** k
        dv = (v / place) % 10
        lo = int(dv)
        frac = dv - lo if et < dur else 0
        if et >= dur:
            lo = int(ch)
        col_img = Image.new("RGBA", (int(dw) + 2, hgt), (0, 0, 0, 0))
        cd = ImageDraw.Draw(col_img)
        off = -frac * hgt               # um dígito por janela: o próximo sobe de baixo, recortado
        cd.text((0, off), str(lo), font=f, fill=col)
        cd.text((0, off + hgt), str((lo + 1) % 10), font=f, fill=col)
        img.alpha_composite(col_img, (int(x), 0))
        x += dw
        k -= 1
    if suffix:
        d.text((x, 0), suffix, font=f, fill=col)
    if el.get("label"):
        lab = el_text(ctx, {"text": el["label"].upper(), "size": 44, "font": "head"}, et)
        out = Image.new("RGBA", (W, img.height + lab.height), (0, 0, 0, 0))
        out.alpha_composite(img, ((W - img.width) // 2, 0))
        out.alpha_composite(lab, (0, img.height))
        return out
    return img


def node_box(ctx, text, w, active, num=None, color="accent"):
    f = ctx.font(44, "body")
    lines = wrap(f, text, w - (110 if num is not None else 60))
    h = max(110, 40 + len(lines) * 54)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    border = ctx.c(color) if active else ctx.c("muted", 160)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=ctx.c("panel", 245), outline=border, width=5 if active else 3)
    x0 = 30
    if num is not None:
        d.ellipse((24, h / 2 - 32, 88, h / 2 + 32), fill=ctx.c(color) if active else ctx.c("muted", 200))
        nf = ctx.font(38)
        s = str(num)
        d.text((56 - nf.getlength(s) / 2, h / 2 - 24), s, font=nf, fill=ctx.c("ink"))
        x0 = 110
    for i, line in enumerate(lines):
        d.text((x0, (h - len(lines) * 54) / 2 + i * 54), line, font=f, fill=ctx.c("text"))
    return img


def draw_arrow(d, p0, p1, prog, color, width=8, head=26, dashed_t=None):
    if prog <= 0:
        return
    x0, y0 = p0
    x1, y1 = p1
    xe, ye = x0 + (x1 - x0) * prog, y0 + (y1 - y0) * prog
    d.line((x0, y0, xe, ye), fill=color, width=width)
    if prog >= 0.98:
        ang = math.atan2(y1 - y0, x1 - x0)
        pts = [(x1, y1), (x1 - head * math.cos(ang - 0.45), y1 - head * math.sin(ang - 0.45)),
               (x1 - head * math.cos(ang + 0.45), y1 - head * math.sin(ang + 0.45))]
        d.polygon(pts, fill=color)
        if dashed_t is not None:                       # pontos correndo pelo fluxo
            L = math.hypot(x1 - x0, y1 - y0)
            for k in range(int(L // 70) + 1):
                s = ((k * 70 + dashed_t * 220) % L) / L
                cx, cy = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
                d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(255, 255, 255, 230))


def el_flow(ctx, el, et):
    """Fluxograma: nós e setas revelados em sequência, com pontos percorrendo as setas."""
    nodes = el["nodes"]
    n = len(nodes)
    step = float(el.get("step", 0.7))
    direction = el.get("direction", "vertical")
    area_w = int(W * float(el.get("w", 0.86)))
    edges = el.get("edges") or [[i, i + 1] for i in range(n - 1)]
    pos = []
    if el.get("positions"):
        pos = [(p[0] * area_w, p[1]) for p in el["positions"]]
        box_w = int(area_w * float(el.get("node_w", 0.42)))
    elif direction == "horizontal":
        box_w = int((area_w - 40 * (n - 1)) / n)
        pos = [(i * (box_w + 40) + box_w / 2, 0.5) for i in range(n)]
    elif direction == "zigzag":
        box_w = int(area_w * 0.56)
        pos = [((0.3 if i % 2 == 0 else 0.7) * area_w, i / max(1, n - 1)) for i in range(n)]
    else:
        box_w = int(area_w * 0.78)
        pos = [(area_w / 2, i / max(1, n - 1)) for i in range(n)]
    boxes = [node_box(ctx, nd["text"] if isinstance(nd, dict) else nd, box_w, False,
                      (i + 1) if el.get("numbers", True) else None) for i, nd in enumerate(nodes)]
    bh = max(b.height for b in boxes)
    area_h = int(H * float(el.get("h", 0.5)))
    if direction == "horizontal":
        area_h = bh + 40
    img = Image.new("RGBA", (area_w, area_h), (0, 0, 0, 0))
    centers = [(px, bh / 2 + 10 + py * (area_h - bh - 20)) for px, py in pos]
    d = ImageDraw.Draw(img)
    revealed = int(et / step) + 1
    for (a, b) in edges:
        ta = a * step
        prog = clamp((et - ta - 0.25) / (step * 0.6)) if b < revealed + 1 else 0
        (ax, ay), (bx, by) = centers[a], centers[b]
        if direction == "horizontal":
            p0, p1 = (ax + box_w / 2, ay), (bx - box_w / 2 - 6, by)
        else:
            dy = by - ay
            p0 = (ax, ay + (boxes[a].height / 2 if dy > 0 else -boxes[a].height / 2))
            p1 = (bx, by - (boxes[b].height / 2 + 6 if dy > 0 else -boxes[b].height / 2 - 6))
        draw_arrow(d, p0, p1, prog, ctx.c(el.get("color", "accent")), dashed_t=et if prog >= 1 else None)
    color = el.get("color", "accent")
    for i, nd in enumerate(nodes):
        t0 = i * step
        if et < t0:
            continue
        active = i == min(revealed - 1, n - 1)
        bx = node_box(ctx, nd["text"] if isinstance(nd, dict) else nd, box_w, active,
                      (i + 1) if el.get("numbers", True) else None,
                      nd.get("color", color) if isinstance(nd, dict) else color)
        p = ease_out_back((et - t0) / 0.35)
        if p < 1:
            bx = bx.resize((max(1, int(bx.width * p)), max(1, int(bx.height * p))), Image.BILINEAR)
        cx, cy = centers[i]
        paste(img, bx, cx - bx.width / 2, cy - bx.height / 2)
    return img


def el_timeline(ctx, el, et):
    items = el["items"]
    step = float(el.get("step", 0.8))
    area_h = int(H * float(el.get("h", 0.42)))
    img = Image.new("RGBA", (W, area_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x_line = int(W * 0.17)
    n = len(items)
    ys = [60 + i * (area_h - 120) / max(1, n - 1) for i in range(n)]
    prog_y = ys[0] + (ys[-1] - ys[0]) * clamp(et / (step * max(1, n - 1)))
    d.line((x_line, ys[0], x_line, ys[-1]), fill=ctx.c("muted", 90), width=6)
    d.line((x_line, ys[0], x_line, prog_y), fill=ctx.c("accent"), width=8)
    fl, ft = ctx.font(40), ctx.font(46, "body")
    for i, it in enumerate(items):
        t0 = i * step
        if et < t0:
            continue
        p = ease_out_back((et - t0) / 0.35)
        active = i == min(int(et / step), n - 1)
        r = 34 * p
        col = ctx.c(it.get("color", "alert" if active and el.get("alert_last") and i == n - 1 else "accent"))
        d.ellipse((x_line - r, ys[i] - r, x_line + r, ys[i] + r), fill=col if active else ctx.c("panel"),
                  outline=col, width=5)
        s = str(i + 1)
        d.text((x_line - fl.getlength(s) / 2, ys[i] - 25), s, font=fl, fill=ctx.c("ink") if active else ctx.c("text"))
        a = int(255 * clamp(p))
        tx = x_line + 70 + (1 - clamp(p)) * 60
        if it.get("label"):
            d.text((tx, ys[i] - 58), it["label"].upper(), font=fl, fill=ctx.c("accent", a))
            d.text((tx, ys[i] - 6), it["text"], font=ft, fill=ctx.c("text", a))
        else:
            d.text((tx, ys[i] - 28), it["text"], font=ft, fill=ctx.c("text", a))
    return img


def el_quote(ctx, el, et):
    w = int(W * float(el.get("w", 0.86)))
    f = ctx.font(48, "body")
    lines = wrap(f, "“" + el["text"] + "”", w - 90)
    head = 0
    if el.get("name"):
        head = 120
    h = head + len(lines) * 64 + 80
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(250, 250, 247, 255))
    hl = {strip_word(x) for x in el.get("highlight", [])}
    mp = ease_out_cubic((et - 0.45) / 0.5)
    y = 40
    if el.get("name"):
        if el.get("photo"):
            ph = cover(ctx.image(el["photo"]).convert("RGB"), 84, 84).convert("RGBA")
            m = Image.new("L", (84, 84), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 83, 83), fill=255)
            ph.putalpha(m)
            img.alpha_composite(ph, (40, 30))
        nx = 140 if el.get("photo") else 45
        d.text((nx, 30), el["name"], font=ctx.font(42), fill=(15, 15, 15, 255))
        if el.get("role"):
            d.text((nx, 78), el["role"], font=ctx.font(32, "body"), fill=(100, 100, 100, 255))
        y = head + 10
    for line in lines:
        x = 45
        for word in line.split():
            ww = f.getlength(word)
            if strip_word(word) in hl and mp > 0:
                d.rectangle((x - 4, y + 8, x - 4 + (ww + 8) * mp, y + 58), fill=ctx.c("accent"))
            d.text((x, y), word, font=f, fill=(15, 15, 15, 255))
            x += ww + f.getlength(" ")
        y += 64
    return shadowed(img, 16, (0, 12), 150)


def el_comment(ctx, el, et):
    """Caixa de comentário com a palavra-chave sendo digitada (CTA)."""
    w = int(W * 0.86)
    h = 130
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(28, 30, 36, 245), outline=(80, 84, 96, 255), width=3)
    d.ellipse((24, 25, 104, 105), fill=ctx.c("accent"))
    hf = ctx.font(34)
    ini = (el.get("avatar") or "EU")[:2].upper()
    d.text((64 - hf.getlength(ini) / 2, 45), ini, font=hf, fill=ctx.c("ink"))
    word = el.get("keyword", "QUERO")
    n = int(clamp((et - 0.3) / max(0.3, len(word) * 0.09)) * len(word))
    f = ctx.font(52)
    if n == 0:
        d.text((130, 36), el.get("placeholder", "Adicione um comentário..."), font=ctx.font(40, "body"),
               fill=(140, 140, 150, 255))
    else:
        d.text((130, 32), word[:n], font=f, fill=ctx.c("text"))
    if int(et * 2) % 2 == 0 and n < len(word):
        cx = 130 + (f.getlength(word[:n]) if n else 0) + 4
        d.rectangle((cx, 36, cx + 5, 96), fill=ctx.c("text"))
    sent = n >= len(word)
    d.rounded_rectangle((w - 190, 28, w - 28, h - 28), 36, fill=ctx.c("accent") if sent else (60, 62, 70, 255))
    pf = ctx.font(36)
    d.text((w - 109 - pf.getlength("Publicar") / 2 * 0.0 - pf.getlength("Enviar") / 2, 44), "Enviar", font=pf,
           fill=ctx.c("ink") if sent else (160, 160, 170, 255))
    return img


def el_chat(ctx, el, et):
    """Conversa de WhatsApp/DM: balões entram em sequência com 'digitando...'."""
    msgs = el["messages"]
    step = float(el.get("step", 1.0))
    w = int(W * 0.88)
    f = ctx.font(42, "body")
    area_h = int(H * float(el.get("h", 0.5)))
    img = Image.new("RGBA", (w, area_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 10
    for i, m in enumerate(msgs):
        t0 = i * step
        if et < t0:
            break
        right = m.get("from", "left") == "right"
        lines = wrap(f, m["text"], w * 0.68)
        bw = int(max(f.getlength(ln) for ln in lines) + 60)
        bh = len(lines) * 54 + 36
        x = w - bw if right else 0
        typing = et < t0 + 0.45 and not right
        col = (37, 211, 102, 255) if right and el.get("whatsapp", True) else (ctx.c("accent") if right else (44, 48, 58, 255))
        txt_col = (10, 20, 10, 255) if right else ctx.c("text")
        p = ease_out_back((et - t0) / 0.3)
        if typing:
            d.rounded_rectangle((x, y, x + 150, y + 80), 30, fill=(44, 48, 58, 255))
            for k in range(3):
                a = 0.5 + 0.5 * math.sin(et * 10 - k)
                d.ellipse((x + 34 + k * 34, y + 30, x + 54 + k * 34, y + 50), fill=(200, 200, 210, int(120 + 135 * a)))
            break
        bub = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bub)
        bd.rounded_rectangle((0, 0, bw - 1, bh - 1), 30, fill=col)
        for k, ln in enumerate(lines):
            bd.text((30, 18 + k * 54), ln, font=f, fill=txt_col)
        if p < 1:
            bub = bub.resize((max(1, int(bw * p)), max(1, int(bh * p))), Image.BILINEAR)
        paste(img, bub, x if not right else w - bub.width, y)
        y += bh + 24
    return img


def el_checklist(ctx, el, et):
    items = el["items"]
    step = float(el.get("step", 0.7))
    size = int(el.get("size", 50))
    lh = int(size * 2.2)
    img = Image.new("RGBA", (int(W * 0.86), lh * len(items) + 20), (0, 0, 0, 0))
    f = ctx.font(size, "body")
    while size > 30 and max(f.getlength(it) for it in items) > img.width - 120:   # encolhe para caber
        size -= 2
        f = ctx.font(size, "body")
    d = ImageDraw.Draw(img)
    for i, it in enumerate(items):
        t0 = i * step
        if et < t0:
            continue
        y = 10 + i * lh
        a = int(255 * clamp((et - t0) / 0.25))
        d.rounded_rectangle((0, y, 80, y + 80), 18, outline=ctx.c("accent", a), width=6)
        chk = clamp((et - t0 - 0.25) / 0.25)
        if chk > 0:
            pts = [(16, y + 42), (34, y + 62), (66, y + 20)]
            if chk < 0.5:
                e = chk / 0.5
                pts = [pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * e, pts[0][1] + (pts[1][1] - pts[0][1]) * e)]
            else:
                e = (chk - 0.5) / 0.5
                pts = [pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * e, pts[1][1] + (pts[2][1] - pts[1][1]) * e)]
            d.line(pts, fill=ctx.c("accent"), width=12, joint="curve")
        d.text((110, y + 40), it, font=f, fill=ctx.c("text", a), anchor="lm")
    return img


def el_chart(ctx, el, et):
    kind = el.get("kind", "bar")
    w, h = int(W * 0.86), int(H * float(el.get("h", 0.32)))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    dur = float(el.get("dur", 1.4))
    fl, fv = ctx.font(36, "body"), ctx.font(44)
    if kind == "bar":
        bars = el["bars"]
        n = len(bars)
        mx = max(b["value"] for b in bars) or 1
        gap = 36
        bw = (w - gap * (n - 1)) / n
        for i, b in enumerate(bars):
            p = ease_out_cubic((et - i * dur / n * 0.6) / (dur * 0.6))
            bh = (h - 140) * b["value"] / mx * p
            x = i * (bw + gap)
            col = ctx.c(b.get("color", "accent" if i == n - 1 else "muted"))
            d.rounded_rectangle((x, h - 70 - bh, x + bw, h - 70), 14, fill=col)
            d.text((x + bw / 2 - fl.getlength(b["label"]) / 2, h - 56), b["label"], font=fl, fill=ctx.c("text"))
            if p > 0.05:
                val = f"{b.get('prefix', '')}{b['value'] * p:,.0f}{b.get('suffix', '')}".replace(",", ".")
                d.text((x + bw / 2 - fv.getlength(val) / 2, h - 70 - bh - 56), val, font=fv, fill=ctx.c("text"))
    else:
        pts = el["points"]
        mx, mn = max(pts), min(pts)
        rng = (mx - mn) or 1
        xy = [(40 + i * (w - 80) / (len(pts) - 1), 30 + (h - 100) * (1 - (v - mn) / rng)) for i, v in enumerate(pts)]
        for gy in range(4):
            yy = 30 + gy * (h - 100) / 3
            d.line((40, yy, w - 40, yy), fill=ctx.c("muted", 60), width=2)
        p = clamp(et / dur) * (len(xy) - 1)
        k = int(p)
        seg = xy[:k + 1]
        if k < len(xy) - 1:
            fr = p - k
            seg.append((xy[k][0] + (xy[k + 1][0] - xy[k][0]) * fr, xy[k][1] + (xy[k + 1][1] - xy[k][1]) * fr))
        if len(seg) > 1:
            d.line(seg, fill=ctx.c(el.get("color", "accent")), width=10, joint="curve")
        hx, hy = seg[-1]
        d.ellipse((hx - 18, hy - 18, hx + 18, hy + 18), fill=ctx.c(el.get("color", "accent")))
        d.ellipse((hx - 34, hy - 34, hx + 34, hy + 34), outline=ctx.c(el.get("color", "accent"), 110), width=4)
        for i, lab in enumerate(el.get("labels", [])):
            x = 40 + i * (w - 80) / (len(el["labels"]) - 1)
            d.text((x - fl.getlength(lab) / 2, h - 56), lab, font=fl, fill=ctx.c("text"))
    return img


def el_scoreboard(ctx, el, et):
    left, right = el.get("left", "SIM"), el.get("right", "NÃO")
    score = [0, 0]
    changed = -9
    for st in el.get("steps", []):
        if et >= st[0]:
            if [st[1], st[2]] != score:
                changed = st[0]
            score = [st[1], st[2]]
    f, fs = ctx.font(46), ctx.font(80)
    w, h = int(W * 0.8), 130
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=ctx.c("panel", 245), outline=ctx.c("muted", 120), width=3)
    pulse = 1 + 0.25 * max(0, 1 - (et - changed) / 0.3)
    mid = w / 2
    d.text((30, 38), left.upper(), font=f, fill=ctx.c("accent"))
    d.text((w - 30 - f.getlength(right.upper()), 38), right.upper(), font=f, fill=ctx.c("alert"))
    s = f"{score[0]} × {score[1]}"
    fs2 = ctx.font(80 * pulse)
    d.text((mid - fs2.getlength(s) / 2, 20 - (pulse - 1) * 40), s, font=fs2, fill=ctx.c("text"))
    return img


def el_split(ctx, el, et):
    """Tela dividida A/B (antes/depois, problema/solução), com divisória que se abre."""
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    half = H // 2
    for k, side in enumerate(("a", "b")):
        s = el[side]
        y0 = k * half
        if s.get("image"):
            im = cover(ctx.image(s["image"]).convert("RGB"), W, half).convert("RGBA")
            dim = Image.new("RGBA", (W, half), (0, 0, 0, 90))
            im.alpha_composite(dim)
        else:
            im = Image.new("RGBA", (W, half), ctx.c(s.get("bg", "panel")))
        p = ease_out_cubic((et - k * 0.35) / 0.45)
        dx = int((1 - p) * (W if k == 0 else -W))
        paste(out, im, dx, y0)
        col = ctx.c(s.get("color", "alert" if k == 0 else "accent"))
        tag = el_pill(ctx, {"text": s["label"], "size": 44, "color": s.get("color", "alert" if k == 0 else "accent")}, et)
        paste(out, tag, (W - tag.width) / 2 + dx, y0 + (110 if k == 0 else 90))
        if s.get("text"):
            t = el_title(ctx, {"text": s["text"], "size": 64, "highlight": s.get("highlight", [])}, et - k * 0.35)
            paste(out, t, dx, y0 + half / 2 - t.height / 2)
    d = ImageDraw.Draw(out)
    lw = W * clamp((et - 0.6) / 0.3)
    d.rectangle(((W - lw) / 2, half - 6, (W + lw) / 2, half + 6), fill=ctx.c("text"))
    vs = ctx.font(60)
    if et > 0.8:
        d.ellipse((W / 2 - 60, half - 60, W / 2 + 60, half + 60), fill=ctx.c("text"))
        d.text((W / 2 - vs.getlength("VS") / 2, half - 36), "VS", font=vs, fill=ctx.c("ink"))
    return out


def el_reticle(ctx, el, et):
    """Mira de rastreamento em volta de um ponto (rosto, placa, detalhe) + etiqueta."""
    bx, by, bw, bh = [float(v) for v in el["box"]]
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    p = ease_out_cubic(et / 0.4)
    grow = (1 - p) * 120
    x0, y0, x1, y1 = bx * W - grow, by * H - grow, (bx + bw) * W + grow, (by + bh) * H + grow
    L = min(x1 - x0, y1 - y0) * 0.25
    col = ctx.c(el.get("color", "accent"), int(255 * clamp(p * 1.5)))
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx, cy, cx + sx * L, cy), fill=col, width=8)
        d.line((cx, cy, cx, cy + sy * L), fill=col, width=8)
    if el.get("label") and p > 0.6:
        tag = el_pill(ctx, {"text": el["label"], "size": 32, "color": el.get("color", "accent")}, et)
        paste(out, tag, x0, y1 + 16)
    return out


def el_arrow(ctx, el, et):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    (ax, ay), (bx, by) = el["from"], el["to"]
    draw_arrow(d, (ax * W, ay * H), (bx * W, by * H), ease_out_cubic(et / 0.45), ctx.c(el.get("color", "accent")),
               width=12, head=40)
    return out


# =================================================================== kit de montagem (colagem, figurinhas, vídeo...)
EMOJI_FONT = next((p for p in ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
                               "/System/Library/Fonts/Apple Color Emoji.ttc",
                               "C:/Windows/Fonts/seguiemj.ttf") if os.path.exists(p)), None)


def shadow_cached(ctx, img, key, radius=16, offset=(0, 12), alpha=150):
    """Sombra suave calculada uma vez por formato (vídeo em cartão não precisa recalcular a cada quadro)."""
    pad = radius * 3
    k = ("shadow", key, img.size, radius)
    if k not in ctx.cache:
        sh = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        a = img.getchannel("A").point(lambda v: v * alpha // 255)
        sh.paste(Image.new("RGBA", img.size, (0, 0, 0, 255)), (pad + offset[0], pad + offset[1]), a)
        ctx.cache[k] = sh.filter(ImageFilter.GaussianBlur(radius))
    out = ctx.cache[k].copy()
    out.alpha_composite(img, (pad, pad))
    return out


def decorate(ctx, im, style, el, et):
    """Moldura de mídia: card (borda + cantos), circle, polaroid, full (sem moldura), com etiqueta opcional."""
    im = im.convert("RGBA")
    r = 0 if style == "full" else int(el.get("radius", 30))
    mk = ("mask", im.size, style, r)
    if mk not in ctx.cache:
        if style == "circle":
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).ellipse((0, 0, im.width - 1, im.height - 1), fill=255)
        else:
            m = rounded_mask(im.size, r)
        ctx.cache[mk] = m
    im.putalpha(ctx.cache[mk])
    if style in ("card", "circle", "polaroid"):
        bw = int(el.get("border_w", 8 if style != "polaroid" else 22))
        frame = Image.new("RGBA", (im.width + bw * 2, im.height + bw * 2 + (70 if style == "polaroid" else 0)), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)
        if style == "circle":
            d.ellipse((0, 0, frame.width - 1, frame.height - 1), fill=ctx.c(el.get("border", "text")))
        else:
            d.rounded_rectangle((0, 0, frame.width - 1, frame.height - 1), r + bw, fill=ctx.c(el.get("border", "text")))
        frame.alpha_composite(im, (bw, bw))
        if style == "polaroid" and el.get("label"):
            f = ctx.font(40, "body")
            d.text(((frame.width - f.getlength(el["label"])) / 2, im.height + bw + 12), el["label"], font=f, fill=(20, 20, 20, 255))
        im = frame
    out = shadow_cached(ctx, im, ("deco", style)) if style != "full" else im
    if el.get("label") and style != "polaroid":
        tag = el_pill(ctx, {"text": el["label"], "size": 32, "color": el.get("label_color", "accent")}, et)
        canvas = Image.new("RGBA", (max(out.width, tag.width), out.height + tag.height // 2), (0, 0, 0, 0))
        canvas.alpha_composite(out, ((canvas.width - out.width) // 2, 0))
        canvas.alpha_composite(tag, ((canvas.width - tag.width) // 2, out.height - tag.height // 2 - 30))
        out = canvas
    if el.get("angle"):
        out = out.rotate(float(el["angle"]), expand=True, resample=Image.BICUBIC)
    return out


class ClipReader:
    """Lê um vídeo já no tamanho do quadro (cartão, celular, tela cheia), em sequência, com início e velocidade."""
    def __init__(self, path, fps, w, h, start=0.0, speed=1.0, loop=True):
        self.w, self.h = w, h
        vf = f"setpts=PTS/{speed},fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        cmd = ["ffmpeg", "-loglevel", "error"] + (["-stream_loop", "-1"] if loop else []) + \
              ["-ss", f"{start:.3f}", "-i", path, "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.idx, self.last = -1, Image.new("RGB", (w, h))

    def get(self, idx):
        while self.idx < idx:
            buf = self.proc.stdout.read(self.w * self.h * 3)
            if len(buf) < self.w * self.h * 3:
                break
            self.last = Image.frombytes("RGB", (self.w, self.h), buf)
            self.idx += 1
        return self.last

    def close(self):
        self.proc.kill()


def media_frame(ctx, el, w, h, et, key="src"):
    """Imagem ou quadro de vídeo no tamanho w×h (vídeo: .mp4/.mov/.webm/.mkv)."""
    src = el[key]
    w, h = int(w) // 2 * 2, int(h) // 2 * 2
    if src.lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v")):
        k = ("clip", id(el), key, w, h)
        if k not in ctx.cache:
            ctx.cache[k] = ClipReader(ctx.path(src), ctx.fps, w, h, float(el.get("start", 0)),
                                      float(el.get("speed", 1)), el.get("loop", True))
            ctx.readers.append(ctx.cache[k])
        return ctx.cache[k].get(int(max(0, et) * ctx.fps)).copy()
    z = 1.0 + 0.08 * clamp(et / max(1.0, float(el.get("kb_time", 4))))
    big = cover(ctx.image(src).convert("RGB"), int(w * z), int(h * z))
    x, y = (big.width - w) // 2, (big.height - h) // 2
    return big.crop((x, y, x + w, y + h))


def media_aspect(ctx, src):
    k = ("aspect", src)
    if k not in ctx.cache:
        if src.lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v")):
            info = probe(ctx.path(src))
            ctx.cache[k] = info["height"] / max(1, info["width"])
        else:
            im = ctx.image(src)
            ctx.cache[k] = im.height / im.width
    return ctx.cache[k]


def el_video(ctx, el, et):
    """Vídeo dentro do vídeo: B-roll em cartão, círculo, polaroid ou tela cheia (style full)."""
    style = el.get("style", "card")
    wpx = int(W * float(el.get("w", 0.8)))
    hpx = int(H * float(el["h"])) if el.get("h") else int(wpx * media_aspect(ctx, el["src"]))
    wpx, hpx = wpx // 2 * 2, hpx // 2 * 2
    if style == "full":
        wpx, hpx = W, H
    return decorate(ctx, media_frame(ctx, el, wpx, hpx, et), style, el, et)


def emoji_img(ctx, ch, size):
    k = ("emoji", ch, size)
    if k not in ctx.cache:
        if not EMOJI_FONT:
            ctx.cache[k] = None
        else:
            f = ImageFont.truetype(EMOJI_FONT, 109)
            im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
            bb = im.getbbox() or (0, 0, 160, 160)
            im = im.crop(bb)
            s = size / max(im.size)
            ctx.cache[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return ctx.cache[k]


def die_cut(img, border=14, color=(255, 255, 255, 255)):
    """Contorno branco de adesivo em volta do recorte."""
    pad = border + 4
    canvas = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    canvas.alpha_composite(img, (pad, pad))
    a = canvas.getchannel("A").point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(border * 2 + 1))
    out = Image.new("RGBA", canvas.size, color)
    out.putalpha(a.filter(ImageFilter.GaussianBlur(1)))
    out.alpha_composite(canvas)
    return out


def el_sticker(ctx, el, et):
    """Figurinha: emoji ("emoji"), PNG recortado ("src") ou palavra ("text"), com contorno branco e balanço."""
    size = int(el.get("size", 200))
    k = ("sticker", el.get("emoji"), el.get("src"), el.get("text"), size, el.get("color"), el.get("bw"))
    if k not in ctx.cache:
        if el.get("emoji"):
            base = emoji_img(ctx, el["emoji"], size)
            if base is None:   # sem fonte de emoji: vira palavra
                base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        elif el.get("src"):
            im = ctx.image(el["src"])
            sc = size / max(im.size)
            base = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
            if el.get("bw"):                     # recorte P&B, estilo foto de jornal
                base = to_bw(base)
        else:
            f = ctx.font(int(size * 0.42))
            t = no_emoji(el["text"]).upper()
            tw = f.getlength(t)
            base = Image.new("RGBA", (int(tw + size * 0.5), int(size * 0.7)), (0, 0, 0, 0))
            d = ImageDraw.Draw(base)
            d.rounded_rectangle((0, 0, base.width - 1, base.height - 1), int(size * 0.16), fill=ctx.c(el.get("color", "accent")))
            bb = d.textbbox((0, 0), t, font=f)
            d.text(((base.width - (bb[2] - bb[0])) / 2 - bb[0], (base.height - (bb[3] - bb[1])) / 2 - bb[1]), t, font=f,
                   fill=ctx.c(el.get("text_color", "ink")))
        st = die_cut(base, int(el.get("border", max(6, size // 14)))) if el.get("outline", True) else base
        ctx.cache[k] = shadow_cached(ctx, st, ("sticker", k), 10, (0, 8), 120)
    img = ctx.cache[k]
    ang = float(el.get("angle", 0))
    if el.get("wiggle", True):
        ang += 5 * math.sin(et * 3.2 + size)
    return img.rotate(ang, expand=True, resample=Image.BICUBIC) if abs(ang) > 0.3 else img


COLLAGE_LAYOUTS = {
    1: [(0.5, 0.45, -3)],
    2: [(0.36, 0.38, -7), (0.64, 0.56, 6)],
    3: [(0.33, 0.34, -8), (0.68, 0.45, 7), (0.4, 0.6, -3)],
    4: [(0.3, 0.3, -9), (0.7, 0.34, 7), (0.32, 0.58, 5), (0.68, 0.62, -6)],
    5: [(0.28, 0.28, -9), (0.72, 0.3, 8), (0.5, 0.46, -2), (0.28, 0.64, 6), (0.72, 0.66, -7)],
    6: [(0.27, 0.27, -8), (0.73, 0.28, 7), (0.3, 0.47, 5), (0.7, 0.49, -6), (0.28, 0.68, -4), (0.72, 0.7, 8)],
}


def el_collage(ctx, el, et):
    """Colagem: fotos/vídeos espalhados com rotação, fita adesiva e entrada em sequência (tela cheia)."""
    items = el["items"]
    n = len(items)
    step = float(el.get("step", 0.35))
    lay = el.get("layout") or COLLAGE_LAYOUTS.get(n, COLLAGE_LAYOUTS[6])
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wpx = int(W * float(el.get("w", 0.52 if n <= 3 else 0.44)))
    rnd = random.Random(n)
    for i, it in enumerate(items):
        t0 = i * step
        if et < t0:
            continue
        it = it if isinstance(it, dict) else {"src": it}
        cx, cy, ang = lay[i % len(lay)]
        ang = it.get("angle", ang)
        style = it.get("style", el.get("style", "polaroid"))
        hpx = int(wpx * float(it.get("ratio", 0.78))) // 2 * 2
        wpx = wpx // 2 * 2
        frame_im = media_frame(ctx, it, wpx, hpx, et - t0)
        card = decorate(ctx, frame_im, style, {**it, "angle": 0}, et - t0)
        if el.get("tape", True):
            d = ImageDraw.Draw(card)
            tw, th = int(wpx * 0.32), 46
            tape = Image.new("RGBA", (tw, th), (245, 235, 200, 190))
            tape = tape.rotate(rnd.uniform(-12, 12), expand=True)
            card.alpha_composite(tape, ((card.width - tape.width) // 2, max(0, 40 - tape.height // 2)))
        p = clamp((et - t0) / 0.4)
        sc = 1.25 - 0.25 * ease_out_back(p)
        a_rot = ang + (1 - ease_out_cubic(p)) * 18 * (1 if i % 2 else -1)
        spr = card.rotate(a_rot, expand=True, resample=Image.BICUBIC)
        if abs(sc - 1) > 0.01:
            spr = spr.resize((int(spr.width * sc), int(spr.height * sc)), Image.BILINEAR)
        if p < 1:
            spr.putalpha(spr.getchannel("A").point(lambda v: int(v * clamp(p * 3))))
        paste(out, spr, cx * W - spr.width / 2, cy * H - spr.height / 2)
    return out


def scribble_path(kind, box, seed):
    x, y, w, h = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    rnd = random.Random(seed)
    pts = []
    if kind == "circle":
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2 + 24, h / 2 + 24
        a0 = rnd.uniform(-2.4, -1.6)
        for k in range(90):
            a = a0 + 2 * math.pi * 1.12 * k / 89
            j = 1 + 0.05 * math.sin(k * 0.3 + seed) + 0.03 * (k / 89)
            pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a)))
    elif kind == "underline":
        for k in range(40):
            u = k / 39
            pts.append((x + w * u, y + h + 14 + 8 * math.sin(u * 7 + seed) + rnd.uniform(-1, 1)))
    elif kind == "x":
        pts = [(x, y), (x + w, y + h), None, (x + w, y), (x, y + h)]
    elif kind == "check":
        pts = [(x, y + h * 0.55), (x + w * 0.38, y + h), (x + w, y)]
    elif kind == "box":
        pts = [(x - 10, y - 6), (x + w + 8, y - 12), (x + w + 14, y + h + 8), (x - 6, y + h + 12), (x - 12, y - 2)]
    elif kind == "arrow":      # box = [x0, y0, x1, y1] em fração da tela
        x0, y0, x1, y1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
        mx, my = (x0 + x1) / 2 + (y1 - y0) * 0.25, (y0 + y1) / 2 - (x1 - x0) * 0.25
        for k in range(30):
            u = k / 29
            pts.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1))
        ang = math.atan2(y1 - pts[-3][1], x1 - pts[-3][0])
        pts += [None, (x1 - 60 * math.cos(ang - 0.5), y1 - 60 * math.sin(ang - 0.5)), (x1, y1),
                (x1 - 60 * math.cos(ang + 0.5), y1 - 60 * math.sin(ang + 0.5))]
    return pts


def el_scribble(ctx, el, et):
    """Rabisco de caneta desenhado na hora: circle, underline, arrow, x, check, box."""
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    pts = scribble_path(el.get("kind", "circle"), el["box"], int(el.get("seed", 3)))
    total = sum(1 for p in pts if p is not None)
    n = int(total * clamp(et / float(el.get("dur", 0.45))))
    col = ctx.c(el.get("color", "alert"))
    width = int(el.get("width", 12))
    seg, drawn = [], 0
    for p in pts + [None]:
        if p is None or drawn >= n:
            if len(seg) > 1:
                d.line(seg, fill=col, width=width, joint="curve")
                for q in (seg[0], seg[-1]):
                    d.ellipse((q[0] - width / 2, q[1] - width / 2, q[0] + width / 2, q[1] + width / 2), fill=col)
            seg = []
            if drawn >= n:
                break
            continue
        seg.append(p)
        drawn += 1
    return out


def el_phone(ctx, el, et):
    """Celular com imagem, vídeo ou publicação na tela."""
    sw = int(W * float(el.get("w", 0.56))) // 2 * 2
    sh = int(sw * 2.05) // 2 * 2
    bez = int(sw * 0.045)
    k = ("phone", sw)
    if k not in ctx.cache:
        body = Image.new("RGBA", (sw + bez * 2, sh + bez * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(body)
        d.rounded_rectangle((0, 0, body.width - 1, body.height - 1), int(sw * 0.16), fill=(18, 18, 22, 255),
                            outline=(90, 92, 100, 255), width=4)
        ctx.cache[k] = body
    body = ctx.cache[k].copy()
    if el.get("post"):
        screen = Image.new("RGBA", (sw, sh), (250, 250, 250, 255))
        post = el_post(ctx, {**el["post"], "w_px": sw - 30, "shadow": False}, et)
        screen.alpha_composite(post, ((sw - post.width) // 2, max(0, (sh - post.height) // 2)))
    else:
        screen = media_frame(ctx, el, sw, sh, et).convert("RGBA")
    screen.putalpha(rounded_mask((sw, sh), int(sw * 0.12)))
    body.alpha_composite(screen, (bez, bez))
    d = ImageDraw.Draw(body)
    iw = sw * 0.3
    d.rounded_rectangle((body.width / 2 - iw / 2, bez + 22, body.width / 2 + iw / 2, bez + 22 + sw * 0.075), 30,
                        fill=(0, 0, 0, 255))
    return shadow_cached(ctx, body, ("phone",), 22, (0, 18), 170)


def el_post(ctx, el, et):
    """Card de publicação (style post) ou manchete de notícia (style news). Use só conteúdo real, com fonte."""
    w = int(el.get("w_px") or W * float(el.get("w", 0.84)))
    style = el.get("style", "post")
    fb, fs, fh = ctx.font(38, "body"), ctx.font(30, "body"), ctx.font(54)
    if style == "news":
        lines = wrap(fh, el["text"], w - 80)
        img_h = int(w * 0.56) if el.get("image") else 0
        h = 110 + len(lines) * 66 + img_h + 90
        card = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        d = ImageDraw.Draw(card)
        d.rectangle((0, 0, w, 90), fill=ctx.c(el.get("color", "alert")))
        d.text((40, 24), no_emoji(el.get("source", "FONTE")).upper(), font=ctx.font(40), fill=(255, 255, 255, 255))
        y = 110
        hl = {strip_word(x) for x in el.get("highlight", [])}
        mp = ease_out_cubic((et - 0.4) / 0.4)
        for ln in lines:
            x = 40
            for wd in ln.split():
                ww = fh.getlength(wd)
                if strip_word(wd) in hl and mp > 0:
                    d.rectangle((x - 4, y + 6, x - 4 + (ww + 8) * mp, y + 62), fill=ctx.c("accent"))
                d.text((x, y), wd, font=fh, fill=(15, 15, 18, 255))
                x += ww + fh.getlength(" ")
            y += 66
        if img_h:
            card.alpha_composite(media_frame(ctx, {"src": el["image"]}, w, img_h, et).convert("RGBA"), (0, y + 10))
            y += img_h + 10
        d.text((40, y + 24), no_emoji(el.get("date", "")), font=fs, fill=(110, 110, 120, 255))
    else:
        lines = wrap(fb, el.get("text", ""), w - 60) if el.get("text") else []
        img_h = int(w * float(el.get("ratio", 1.0))) if el.get("image") else 0
        h = 120 + img_h + len(lines) * 50 + 110
        card = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        d = ImageDraw.Draw(card)
        if el.get("avatar"):
            av = media_frame(ctx, {"src": el["avatar"]}, 76, 76, 0).convert("RGBA")
            m = Image.new("L", (76, 76), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 75, 75), fill=255)
            av.putalpha(m)
            card.alpha_composite(av, (24, 22))
        else:
            d.ellipse((24, 22, 100, 98), fill=ctx.c("accent"))
            ini = no_emoji(el.get("name", "?"))[:1].upper()
            d.text((62 - ctx.font(40).getlength(ini) / 2, 34), ini, font=ctx.font(40), fill=ctx.c("ink"))
        name = no_emoji(el.get("name", ""))
        d.text((118, 26), name, font=ctx.font(36), fill=(15, 15, 18, 255))
        if el.get("verified"):
            vx = 118 + ctx.font(36).getlength(name) + 12
            d.ellipse((vx, 32, vx + 30, 62), fill=(56, 151, 240, 255))
            d.line((vx + 8, 47, vx + 13, 53, vx + 22, 40), fill=(255, 255, 255, 255), width=4)
        d.text((118, 66), no_emoji(el.get("sub", "")), font=fs, fill=(120, 120, 130, 255))
        y = 120
        if img_h:
            card.alpha_composite(media_frame(ctx, {"src": el["image"]}, w, img_h, et).convert("RGBA"), (0, y))
            y += img_h + 10
        for ln in lines:
            d.text((30, y), ln, font=fb, fill=(20, 20, 24, 255))
            y += 50
        likes = el.get("likes")
        if likes is not None:
            heart_on = et > float(el.get("like_at", 0.8))
            cx, cy = 50, y + 50
            col = (237, 73, 86, 255) if heart_on else (40, 40, 45, 255)
            d.ellipse((cx - 22, cy - 18, cx, cy + 4), fill=col)
            d.ellipse((cx - 2, cy - 18, cx + 20, cy + 4), fill=col)
            d.polygon([(cx - 22, cy - 4), (cx + 20, cy - 4), (cx - 1, cy + 24)], fill=col)
            d.text((cx + 40, y + 30), f"{likes}", font=ctx.font(36), fill=(20, 20, 24, 255))
            if el.get("comments") is not None:
                d.text((cx + 220, y + 30), f"{el['comments']} comentários", font=fs, fill=(90, 90, 100, 255))
    card.putalpha(rounded_mask(card.size, 28))
    return shadow_cached(ctx, card, ("post", style), 16, (0, 12), 150) if el.get("shadow", True) else card


def el_pins(ctx, el, et):
    """Pinos de mapa caindo com onda, em sequência, com etiqueta (tela cheia)."""
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    step = float(el.get("step", 0.5))
    for i, pn in enumerate(el["pins"]):
        t0 = i * step
        if et < t0:
            continue
        lt = et - t0
        x, y = pn["x"] * W, pn["y"] * H
        col = ctx.c(pn.get("color", el.get("color", "alert")))
        for k in range(2):
            rp = ((lt - k * 0.45) % 1.4) / 1.4 if lt > k * 0.45 else -1
            if rp >= 0:
                rr = 20 + rp * 110
                d.ellipse((x - rr, y - rr * 0.4, x + rr, y + rr * 0.4), outline=col[:3] + (int(200 * (1 - rp)),), width=5)
        drop = (1 - ease_out_back(clamp(lt / 0.4))) * 160 if lt < 0.4 else 0
        py = y - drop
        r = 38
        d.polygon([(x - r * 0.75, py - r * 1.5), (x + r * 0.75, py - r * 1.5), (x, py)], fill=col)
        d.ellipse((x - r, py - r * 2.6, x + r, py - r * 0.6), fill=col)
        d.ellipse((x - r * 0.42, py - r * 2.02, x + r * 0.42, py - r * 1.18), fill=(255, 255, 255, 255))
        if pn.get("label") and lt > 0.3:
            tag = el_pill(ctx, {"text": pn["label"], "size": 34, "color": pn.get("color", el.get("color", "alert"))}, lt)
            lx = min(max(10, x - tag.width / 2), W - tag.width - 10)
            out.alpha_composite(tag, (int(lx), int(y + 18)))
    return out


MESES = ["JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO",
         "NOVEMBRO", "DEZEMBRO"]


def el_calendar(ctx, el, et):
    w = int(W * float(el.get("w", 0.5)))
    h = int(w * 1.05)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 36, fill=(255, 255, 255, 255))
    d.rounded_rectangle((0, 0, w - 1, int(h * 0.28)), 36, fill=ctx.c(el.get("color", "alert")))
    d.rectangle((0, int(h * 0.18), w - 1, int(h * 0.28)), fill=ctx.c(el.get("color", "alert")))
    for k in range(2):                       # argolas (atrás do nome do mês)
        cx = w * (0.18 + 0.64 * k)
        d.rounded_rectangle((cx - 12, -14, cx + 12, 34), 10, fill=(60, 60, 70, 255))
    m = str(el.get("month", ""))
    m = MESES[int(m) - 1] if m.isdigit() else m.upper()
    fm = ctx.font(int(w * 0.11))
    if fm.getlength(m) > w * 0.86:
        fm = ctx.font(int(w * 0.11 * w * 0.86 / fm.getlength(m)))
    d.text(((w - fm.getlength(m)) / 2, h * 0.07), m, font=fm, fill=(255, 255, 255, 255))
    day = str(el.get("day", ""))
    fd = ctx.font(int(w * 0.42))
    bb = d.textbbox((0, 0), day, font=fd)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], h * 0.36 - bb[1]), day, font=fd, fill=(20, 20, 24, 255))
    if el.get("caption"):
        fc = ctx.font(int(w * 0.075), "body")
        c = no_emoji(el["caption"])
        d.text(((w - fc.getlength(c)) / 2, h * 0.84), c, font=fc, fill=(100, 100, 110, 255))
    flip = clamp(et / 0.4)
    card = shadow_cached(ctx, card, ("cal",), 16, (0, 12), 150)
    if flip < 1:
        card = card.resize((card.width, max(1, int(card.height * ease_out_back(flip)))), Image.BILINEAR)
    return card


def el_icons(ctx, el, et):
    """Grade de figurinhas com legenda (ex.: 🚑 SAMU · 🏫 Escola · 💡 Iluminação)."""
    items = el["items"]
    cols = int(el.get("cols", min(3, len(items))))
    rows = math.ceil(len(items) / cols)
    cw = W * 0.9 / cols
    size = int(el.get("size", 170))
    ch = size + 110
    out = Image.new("RGBA", (W, int(rows * ch + 20)), (0, 0, 0, 0))
    step = float(el.get("step", 0.35))
    f = ctx.font(40)
    for i, it in enumerate(items):
        t0 = i * step
        if et < t0:
            continue
        col, row = i % cols, i // cols
        n_in_row = min(cols, len(items) - row * cols)
        x0 = (W - n_in_row * cw) / 2 + col * cw + cw / 2
        st = el_sticker(ctx, {"emoji": it.get("emoji"), "src": it.get("src"), "text": it.get("text_sticker"),
                              "size": size, "wiggle": True}, et + i)
        p = ease_out_back(clamp((et - t0) / 0.35))
        if p < 1:
            st = st.resize((max(1, int(st.width * p)), max(1, int(st.height * p))), Image.BILINEAR)
        paste(out, st, x0 - st.width / 2, row * ch + size / 2 + 20 - st.height / 2)
        lab = no_emoji(it.get("label", "")).upper()
        if lab and et - t0 > 0.15:
            ImageDraw.Draw(out).text((x0 - f.getlength(lab) / 2, row * ch + size + 36), lab, font=f,
                                     fill=ctx.c("text"), stroke_width=4, stroke_fill=(0, 0, 0, 200))
    return out


def el_ring(ctx, el, et):
    """Anel de porcentagem que enche com contador no meio."""
    size = int(el.get("size", 420))
    v = float(el.get("value", 75)) * ease_out_cubic(et / float(el.get("dur", 1.3)))
    img = Image.new("RGBA", (size, size + 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wd = int(size * 0.1)
    d.ellipse((wd / 2, wd / 2, size - wd / 2, size - wd / 2), outline=ctx.c("muted", 80), width=wd)
    if v > 0:
        d.arc((wd / 2, wd / 2, size - wd / 2, size - wd / 2), -90, -90 + 360 * v / 100, fill=ctx.c(el.get("color", "accent")),
              width=wd)
    t = f"{v:.0f}%"
    f = ctx.font(int(size * 0.26))
    d.text(((size - f.getlength(t)) / 2, size / 2 - size * 0.17), t, font=f, fill=ctx.c("text"))
    if el.get("label"):
        fl = ctx.font(40, "body")
        lab = no_emoji(el["label"])
        d.text(((size - fl.getlength(lab)) / 2, size + 20), lab, font=fl, fill=ctx.c("text"))
    return img


# ----------------------------------------------------------------- estética de colagem de papel
PAPER_FONTS = [f for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                           "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                           "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
                           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                           "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/timesbd.ttf",
                           "C:/Windows/Fonts/courbd.ttf", "C:/Windows/Fonts/arialbd.ttf") if os.path.exists(f)]
SERIF_FONT = PAPER_FONTS[0] if PAPER_FONTS else None
RANSOM_COLORS = ["#F4EFE4", "#E8C547", "#C73428", "#1D2F78", "#222120", "#FFFFFF", "#B2D24B"]


def paper_texture(w, h, color, seed=1, fibers=False, strength=8):
    """Papel: cor + ruído fino + manchas suaves (+ fibras, para papel kraft)."""
    rng = np.random.default_rng(seed)
    base = np.full((h, w, 3), color[:3], np.float32)
    base += rng.normal(0, strength, (h, w, 1))
    blot = Image.fromarray(rng.integers(0, 255, (max(2, h // 60), max(2, w // 60)), dtype=np.uint8), "L")
    blot = np.asarray(blot.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30)), np.float32)
    base += (blot[..., None] - 128) * 0.06
    if fibers:
        fib = rng.normal(0, 1, (h // 2, w // 8)).astype(np.float32)
        fib = np.asarray(Image.fromarray(((fib + 3) * 40).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR),
                         np.float32)
        base += (fib[..., None] - 120) * 0.10
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


def font_file(ctx, name, size):
    if name == "serif" and SERIF_FONT:
        return ImageFont.truetype(SERIF_FONT, int(size))
    return ctx.font(size, "body" if name == "body" else "head")


def el_ransom(ctx, el, et):
    """Letras recortadas de revista: cada letra numa caixinha de cor, fonte e inclinação diferentes."""
    text = no_emoji(el["text"])
    size = int(el.get("size", 120))
    step = float(el.get("step", 0.06))
    k = ("ransom", text, size, str(el.get("colors")))
    if k not in ctx.cache:
        rng = random.Random(el.get("seed", text))
        cols = [ctx.c(c) for c in el.get("colors", RANSOM_COLORS)]
        fonts = [ImageFont.truetype(f, size) for f in PAPER_FONTS] + [ctx.font(size)] * 2
        tiles = []
        for ch in text:
            if ch == " ":
                tiles.append(None)
                continue
            f = rng.choice(fonts)
            bg = rng.choice(cols)
            lum = 0.3 * bg[0] + 0.59 * bg[1] + 0.11 * bg[2]
            fg = (34, 33, 32, 255) if lum > 140 else (255, 255, 255, 255)
            if rng.random() < 0.25 and lum > 140:
                fg = ctx.c("#C73428")
            bb = f.getbbox(ch)
            pw, ph = int(size * rng.uniform(0.12, 0.22)), int(size * rng.uniform(0.08, 0.16))
            t = paper_texture(bb[2] - bb[0] + pw * 2, int(size * 1.0) + ph * 2, bg, rng.randrange(999), strength=10)
            ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch.upper() if el.get("upper", True) else ch,
                                   font=f, fill=fg, anchor="mm")
            t = t.rotate(rng.uniform(-8, 8), expand=True, resample=Image.BICUBIC)
            tiles.append((t, rng.uniform(-0.06, 0.06) * size))
        # quebra em linhas por palavra
        words, cur = [], []
        for tl in tiles:
            if tl is None:
                words.append(cur)
                cur = []
            else:
                cur.append(tl)
        words.append(cur)
        gap = int(size * 0.32)
        lines, line, lw = [], [], 0
        for wd in words:
            ww = sum(t.width - 6 for t, _ in wd)
            if line and lw + gap + ww > W * 0.9:
                lines.append(line)
                line, lw = [], 0
            line.append(wd)
            lw += ww + (gap if lw else 0)
        lines.append(line)
        lh = int(size * 1.45)
        canvas_w = int(W * 0.94)
        place_list, y, n = [], 0, 0
        for ln in lines:
            tot = sum(sum(t.width - 6 for t, _ in wd) for wd in ln) + gap * (len(ln) - 1)
            x = (canvas_w - tot) / 2
            for wd in ln:
                for t, jy in wd:
                    place_list.append((t, int(x), int(y + jy + (lh - t.height) / 2), n))
                    x += t.width - 6
                    n += 1
                x += gap
            y += lh
        ctx.cache[k] = (place_list, canvas_w, int(y + size * 0.3))
    place_list, cw, chh = ctx.cache[k]
    img = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    for t, x, y, n in place_list:
        lt = et - n * step
        if lt < 0:
            continue
        s = 1.25 if lt < 0.05 else 1.0                       # entra "batendo", sem suavizar (stop-motion)
        tt = t if s == 1 else t.resize((int(t.width * s), int(t.height * s)))
        ox, oy = x - (tt.width - t.width) // 2, y - (tt.height - t.height) // 2
        a = tt.getchannel("A")
        shadow = Image.new("RGBA", tt.size, (0, 0, 0, 90))
        shadow.putalpha(a.point(lambda v: v * 90 // 255))
        sh.alpha_composite(shadow, (max(0, ox + 6), max(0, oy + 8)))
        img.alpha_composite(tt, (max(0, ox), max(0, oy)))
    sh.alpha_composite(img)
    return sh


def el_cutstrip(ctx, el, et):
    """Tesoura recortando uma tira de papel com a manchete; depois a tira "solta" do papel."""
    text = no_emoji(el["text"])
    size = int(el.get("size", 70))
    dur = float(el.get("dur", 1.1))
    k = ("cutstrip", text, size, el.get("color"), el.get("font", "serif"))
    if k not in ctx.cache:
        f = font_file(ctx, el.get("font", "serif"), size)
        lines = wrap(f, text, W * 0.78)
        lh = int(size * 1.2)
        sw, shh = int(W * 0.86), lh * len(lines) + int(size * 0.9)
        strip = paper_texture(sw, shh, ctx.c(el.get("color", "#F4EFE4")), 7, strength=6)
        d = ImageDraw.Draw(strip)
        for n, ln in enumerate(lines):
            d.text((sw / 2, size * 0.45 + n * lh + lh / 2), ln, font=f, fill=ctx.c(el.get("text_color", "#1B1B1B")),
                   anchor="mm")
        ctx.cache[k] = strip
    strip = ctx.cache[k]
    pad = 90
    img = Image.new("RGBA", (strip.width + pad * 2, strip.height + pad * 2), (0, 0, 0, 0))
    p = clamp(et / dur)
    perim = 2 * (strip.width + strip.height)
    if p < 1:
        img.alpha_composite(strip, (pad, pad))
        d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = pad - 8, pad - 8, pad + strip.width + 8, pad + strip.height + 8
        pts = [(x0, y1), (x1, y1), (x1, y0), (x0, y0), (x0, y1)]       # contorno pontilhado
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            for s0 in range(0, int(L), 28):
                u0, u1 = s0 / L, min(1, (s0 + 14) / L)
                d.line((a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0,
                        a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1), fill=(30, 30, 30, 200), width=4)
        dist, pos = p * perim, None                                   # tesoura percorre o contorno
        for a, b in zip(pts, pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if dist <= L:
                pos = (a[0] + (b[0] - a[0]) * dist / L, a[1] + (b[1] - a[1]) * dist / L)
                break
            dist -= L
        sc = emoji_img(ctx, "✂️", 120)
        if sc is not None and pos:
            snip = 8 * math.sin(et * 40)
            sc2 = sc.rotate(snip, expand=True, resample=Image.BICUBIC)
            img.alpha_composite(sc2, (int(pos[0] - sc2.width / 2), int(pos[1] - sc2.height / 2)))
        return img
    lift = clamp((et - dur) / 0.2)
    st = shadow_cached(ctx, strip, ("cutstrip", k), 14, (0, 14), 150)
    st = st.rotate(float(el.get("angle", -3)) * lift, expand=True, resample=Image.BICUBIC)
    img = Image.new("RGBA", (st.width + 40, st.height + 80), (0, 0, 0, 0))
    img.alpha_composite(st, (20, int(40 - 30 * lift)))
    return img


def to_bw(im):
    a = im.getchannel("A")
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    out = Image.merge("RGBA", (g, g, g, a))
    return out


# ----------------------------------------------------------------- interface "flat" (referência: @ninja.automacoes)
def el_prompt(ctx, el, et):
    """Barra de pedido (estilo assistente de IA) digitando a frase; botão de enviar acende no fim."""
    text = no_emoji(el.get("text", ""))
    w, h = int(el.get("width", 940)), 132
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(255, 255, 255, 255), outline=(220, 220, 228, 255), width=3)
    t0, dur = float(el.get("type_delay", 0.3)), float(el.get("type_time", 1.6))
    n = int(len(text) * clamp((et - t0) / dur))
    f = ctx.font(int(el.get("size", 44)), "body")
    while f.size > 24 and f.getlength(text) > w - 220:
        f = ctx.font(f.size - 2, "body")
    cursor = "|" if n < len(text) and int(et * 2.5) % 2 == 0 else ""
    shown = text[:n] + cursor if n else el.get("placeholder", "Pergunte qualquer coisa")
    d.text((54, h / 2), shown, font=f, anchor="lm", fill=(17, 17, 17, 255) if n else (150, 150, 160, 255))
    done = n >= len(text)
    r = int(42 * (1 + (0.1 * math.sin(et * 10) if done else 0)))
    bx, by = w - 72, h // 2
    d.ellipse((bx - r, by - r, bx + r, by + r), fill=ctx.c(el.get("color", "#0055FF")) if done else (200, 200, 210, 255))
    d.polygon([(bx - 15, by + 2), (bx, by - 15), (bx + 15, by + 2)], fill=(255, 255, 255, 255))
    d.line((bx, by - 8, bx, by + 16), fill=(255, 255, 255, 255), width=7)
    return shadowed(img, 20, (0, 12), 80)


def el_pricetag(ctx, el, et):
    """Etiqueta de preço/afirmação que é riscada em vermelho (gancho contrário: "não venda, use assim")."""
    title, price = no_emoji(el.get("text", "À VENDA")), no_emoji(el.get("price", ""))
    ft, fp = ctx.font(int(el.get("size", 64))), ctx.font(int(el.get("size", 64) * 1.5))
    w = int(max(ft.getlength(title), fp.getlength(price)) + 140)
    h = int(ft.size * 1.6 + (fp.size * 1.3 if price else 0) + 40)
    img = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 26, fill=ctx.c(el.get("bg", "#FFD700")), outline=(17, 17, 17, 255), width=5)
    d.ellipse((60, 30 + h / 2 - 14, 88, 30 + h / 2 + 14), fill=(255, 255, 255, 255), outline=(17, 17, 17, 255), width=4)
    d.text((30 + w / 2 + 20, 30 + ft.size * 0.9), title, font=ft, anchor="mm", fill=(17, 17, 17, 255))
    if price:
        d.text((30 + w / 2 + 20, 30 + ft.size * 1.6 + fp.size * 0.6), price, font=fp, anchor="mm", fill=(17, 17, 17, 255))
    p = clamp((et - float(el.get("strike_at", 0.6))) / 0.3)
    if p > 0:
        for k, (a, b) in enumerate((((10, 30 + h * 0.15), (w + 50, 30 + h * 0.85)), ((10, 30 + h * 0.85), (w + 50, 30 + h * 0.15)))):
            pk = clamp(p * 2 - k)
            if pk > 0 and (k == 0 or el.get("x_mark", True)):
                d.line((a[0], a[1], a[0] + (b[0] - a[0]) * pk, a[1] + (b[1] - a[1]) * pk), fill=ctx.c("#E23B2A"), width=16)
    return img.rotate(float(el.get("angle", -4)), expand=True, resample=Image.BICUBIC)


def el_gauge(ctx, el, et):
    """Velocímetro: ponteiro vai de "LENTO" ao valor final, com número contando."""
    size = int(el.get("size", 560))
    v = clamp(float(el.get("value", 90)) / 100) * ease_out_back(clamp(et / float(el.get("dur", 1.2))))
    img = Image.new("RGBA", (size, int(size * 0.78)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wd = int(size * 0.09)
    box = (wd, wd, size - wd, size - wd)
    segs = [("#E23B2A", 180, 240), ("#FFD700", 240, 300), ("#22C55E", 300, 360)]
    for col, a0, a1 in segs:
        d.arc(box, a0, a1, fill=ctx.c(col), width=wd)
    cx, cy = size / 2, size / 2
    ang = math.radians(180 + 180 * clamp(v, 0, 1.05))
    L = size * 0.36
    d.line((cx, cy, cx + L * math.cos(ang), cy + L * math.sin(ang)), fill=ctx.c(el.get("needle", "text")), width=14)
    d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=ctx.c(el.get("needle", "text")))
    fl = ctx.font(int(size * 0.06), "body")
    d.text((wd, cy + 30), no_emoji(el.get("low", "LENTO")), font=fl, fill=ctx.c("muted"))
    d.text((size - wd, cy + 30), no_emoji(el.get("high", "RÁPIDO")), font=fl, fill=ctx.c("muted"), anchor="ra")
    label = el.get("label") or f"{v * float(el.get('max', 100)):.0f}{el.get('suffix', '')}"
    d.text((cx, cy + size * 0.16), no_emoji(label), font=ctx.font(int(size * 0.13)), anchor="mm", fill=ctx.c("text"))
    return img


def el_step(ctx, el, et):
    """Passo numerado ("1  ABRA O APLICATIVO") — bolinha azul com número + cartão branco."""
    n, text = str(el.get("n", 1)), no_emoji(el.get("text", "")).upper()
    f = ctx.font(int(el.get("size", 50)))
    w, h = int(f.getlength(text) + 200), int(f.size * 2.2)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=ctx.c(el.get("bg", "#FFFFFF")), outline=(17, 17, 17, 255), width=4)
    d.ellipse((12, 12, h - 12, h - 12), fill=ctx.c(el.get("color", "#0055FF")))
    d.text((h / 2, h / 2), n, font=f, anchor="mm", fill=(255, 255, 255, 255))
    d.text((h + 20, h / 2), text, font=f, anchor="lm", fill=(17, 17, 17, 255))
    return shadowed(img, 14, (0, 10), 70)


def el_badge(ctx, el, et):
    """Selo flutuante curto ("SÓ VOCÊ DIGITA", "ACHOU SOZINHO") que balança de leve."""
    text = no_emoji(el.get("text", "")).upper()
    f = ctx.font(int(el.get("size", 40)))
    w, h = int(f.getlength(text) + 70), int(f.size * 1.9)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 18, fill=ctx.c(el.get("bg", "#111111")))
    d.text((w / 2, h / 2), text, font=f, anchor="mm", fill=ctx.c(el.get("color", "#FFD700")))
    ang = float(el.get("angle", 3)) + math.sin(et * 3) * 2
    return shadowed(img, 12, (0, 8), 80).rotate(ang, expand=True, resample=Image.BICUBIC)


def avatar_circle(ctx, el, size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if el.get("avatar"):
        a = cover(ctx.image(el["avatar"]), size, size)
        img.paste(a, (0, 0), rounded_mask((size, size), size // 2))
    else:
        d = ImageDraw.Draw(img)
        d.ellipse((0, 0, size - 1, size - 1), fill=ctx.c("accent"))
        ini = "".join(p[0] for p in el.get("handle", "@").strip("@").replace(".", " ").replace("_", " ").split()[:2]).upper()
        d.text((size / 2, size / 2), ini or "@", font=ctx.font(int(size * 0.38)), anchor="mm", fill=ctx.c("ink"))
    return img


def el_profile(ctx, el, et):
    """Tela de perfil com botão SEGUIR sendo tocado (CTA de seguir no meio do vídeo)."""
    w, h = 900, 620
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 48, fill=(255, 255, 255, 255))
    img.alpha_composite(avatar_circle(ctx, el, 200), (60, 60))
    fh, fb, fs = ctx.font(46), ctx.font(36, "body"), ctx.font(30, "body")
    d.text((300, 90), no_emoji(el.get("handle", "@perfil")), font=fh, fill=(17, 17, 17, 255))
    stats = el.get("stats", [])          # só números reais; sem stats mostra o nome
    if not stats and el.get("name"):
        d.text((300, 170), no_emoji(el["name"]), font=fb, fill=(60, 60, 70, 255))
    for i, (lab, val) in enumerate(stats):
        x = 300 + i * 190
        d.text((x, 170), str(val), font=fb, fill=(17, 17, 17, 255))
        d.text((x, 214), lab, font=fs, fill=(110, 110, 120, 255))
    d.text((60, 300), no_emoji(el.get("bio", "")), font=fs, fill=(60, 60, 70, 255))
    tap = float(el.get("tap_at", 0.9))
    followed = et >= tap + 0.15
    press = 0.94 if tap <= et < tap + 0.15 else 1.0
    bx0, by0, bx1, by1 = 60, 420, w - 60, 540
    cxm, cym = (bx0 + bx1) / 2, (by0 + by1) / 2
    hw, hh = (bx1 - bx0) / 2 * press, (by1 - by0) / 2 * press
    d.rounded_rectangle((cxm - hw, cym - hh, cxm + hw, cym + hh), 24,
                        fill=(239, 239, 244, 255) if followed else ctx.c(el.get("color", "#0055FF")))
    d.text((cxm, cym), "SEGUINDO" if followed else no_emoji(el.get("button", "SEGUIR")),
           font=ctx.font(44), anchor="mm", fill=(17, 17, 17, 255) if followed else (255, 255, 255, 255))
    if et < tap + 0.5:                                    # dedo/círculo de toque
        k = clamp((et - (tap - 0.5)) / 0.5)
        fx, fy = cxm + (1 - k) * 260, cym + (1 - k) * 220
        r = 34 + (12 if tap <= et < tap + 0.15 else 0)
        d.ellipse((fx - r, fy - r, fx + r, fy + r), fill=(17, 17, 17, 90), outline=(255, 255, 255, 230), width=5)
    return shadowed(img, 24, (0, 16), 90)


def el_dm(ctx, el, et):
    """Mensagem direta sendo enviada para um amigo ("Manda pra um parceiro") — CTA de compartilhar."""
    w, h = 900, 520
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 44, fill=(255, 255, 255, 255))
    fh, fb = ctx.font(40), ctx.font(36, "body")
    d.text((50, 50), no_emoji(el.get("title", "Enviar para")), font=fh, fill=(17, 17, 17, 255))
    names = el.get("names", ["Parceiro", "Família", "Grupo do bairro"])
    sel = int(el.get("select", 0))
    for i, nm in enumerate(names[:3]):
        y = 140 + i * 100
        ImageDraw.Draw(img).ellipse((50, y, 120, y + 70), fill=ctx.c(["#0055FF", "#E25C38", "#22C55E"][i % 3]))
        d.text((85, y + 35), nm[:1].upper(), font=fh, anchor="mm", fill=(255, 255, 255, 255))
        d.text((150, y + 35), no_emoji(nm), font=fb, anchor="lm", fill=(17, 17, 17, 255))
        on = i == sel and et > 0.5
        d.ellipse((w - 110, y + 10, w - 60, y + 60), outline=(180, 180, 190, 255), width=4,
                  fill=ctx.c("#0055FF") if on else None)
    sent = et > float(el.get("send_at", 1.2))
    d.rounded_rectangle((50, h - 100, w - 50, h - 30), 20, fill=(34, 197, 94, 255) if sent else ctx.c("#0055FF"))
    d.text((w / 2, h - 65), "ENVIADO" if sent else no_emoji(el.get("button", "ENVIAR")), font=fh, anchor="mm",
           fill=(255, 255, 255, 255))
    return shadowed(img, 24, (0, 16), 90)


def el_terminal(ctx, el, et):
    """Janela estilo computador (3 bolinhas) com linhas aparecendo e marcando ✓ — "o sistema resolveu"."""
    lines = [no_emoji(x) for x in el.get("lines", [])]
    w = int(el.get("width", 920))
    fm = ImageFont.truetype(next((p for p in ("/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
                                              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
                                              "C:/Windows/Fonts/courbd.ttf") if os.path.exists(p)), ctx.font_body), 34)
    h = 110 + 64 * max(1, len(lines)) + 30
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    dark = el.get("dark", True)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=(20, 22, 28, 255) if dark else (255, 255, 255, 255),
                        outline=(60, 64, 72, 255) if dark else (220, 220, 228, 255), width=3)
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        d.ellipse((30 + i * 44, 28, 58 + i * 44, 56), fill=ctx.c(c))
    if el.get("title"):
        d.text((w / 2, 42), no_emoji(el["title"]), font=ctx.font(28, "body"), anchor="mm", fill=(150, 150, 160, 255))
    step = float(el.get("step", 0.45))
    txt = (235, 235, 240, 255) if dark else (17, 17, 17, 255)
    for i, ln in enumerate(lines):
        t0 = 0.3 + i * step
        if et < t0:
            break
        y = 110 + i * 64
        n = int(len(ln) * clamp((et - t0) / (step * 0.7)))
        d.text((40, y), "> " + ln[:n], font=fm, fill=txt)
        if et > t0 + step * 0.8:
            d.text((w - 60, y), "OK", font=fm, fill=ctx.c("#22C55E"), anchor="ra")
    return shadowed(img, 22, (0, 14), 100)


RENDER = {"title": el_title, "text": el_text, "pill": el_pill, "stamp": el_stamp, "image": el_image,
          "counter": el_counter, "flow": el_flow, "timeline": el_timeline, "quote": el_quote,
          "comment": el_comment, "chat": el_chat, "checklist": el_checklist, "chart": el_chart,
          "scoreboard": el_scoreboard, "split": el_split, "reticle": el_reticle, "arrow": el_arrow,
          "video": el_video, "sticker": el_sticker, "collage": el_collage, "scribble": el_scribble,
          "phone": el_phone, "post": el_post, "pins": el_pins, "calendar": el_calendar, "icons": el_icons,
          "ring": el_ring, "ransom": el_ransom, "cutstrip": el_cutstrip,
          "prompt": el_prompt, "pricetag": el_pricetag, "gauge": el_gauge, "step": el_step, "badge": el_badge,
          "profile": el_profile, "dm": el_dm, "terminal": el_terminal}
FULLSCREEN = {"split", "reticle", "arrow", "collage", "scribble", "pins"}
DEFAULT_ENTER = {"title": "pop", "text": "slide_up", "pill": "slide_up", "stamp": "stamp", "image": "pop",
                 "counter": "pop", "flow": "none", "timeline": "none", "quote": "slide_up", "comment": "slide_up",
                 "chat": "none", "checklist": "none", "chart": "fade", "scoreboard": "slide_down", "split": "none",
                 "reticle": "none", "arrow": "none", "video": "pop", "sticker": "pop", "collage": "none",
                 "scribble": "none", "phone": "slide_up", "post": "pop", "pins": "none", "calendar": "none",
                 "icons": "none", "ring": "pop", "ransom": "none", "cutstrip": "none", "prompt": "slide_up",
                 "pricetag": "pop", "gauge": "pop", "step": "slide_left", "badge": "pop", "profile": "slide_up",
                 "dm": "slide_up", "terminal": "pop"}
DEFAULT_Y = {"title": 0.2, "text": 0.32, "pill": 0.31, "stamp": 0.5, "image": 0.5, "counter": 0.5, "flow": 0.52,
             "timeline": 0.52, "quote": 0.55, "comment": 0.62, "chat": 0.52, "checklist": 0.5, "chart": 0.55,
             "scoreboard": 0.1, "video": 0.5, "sticker": 0.5, "phone": 0.52, "post": 0.5, "calendar": 0.45,
             "icons": 0.5, "ring": 0.48, "ransom": 0.3, "cutstrip": 0.3, "prompt": 0.78,
             "pricetag": 0.42, "gauge": 0.45, "step": 0.4, "badge": 0.3, "profile": 0.5, "dm": 0.5, "terminal": 0.5}


# =================================================================== renderizador
class Explainer:
    def __init__(self, story, base):
        self.s = story
        self.ctx = Ctx(story, base)
        self.scenes = story["scenes"]
        self.starts, acc = [], 0.0
        for sc in self.scenes:
            self.starts.append(acc)
            acc += float(sc.get("duration", 3))
        self.total = acc
        self.readers, self.end_cache = {}, {}
        self.words = self.build_captions()

    # ---------- legendas palavra a palavra
    def build_captions(self):
        cap = self.s.get("captions", {"auto": True})
        if cap is False or cap.get("off"):
            return []
        words = []
        if cap.get("words"):                  # tempos exatos gerados pelo narrate.py
            with open(self.ctx.path(cap["words"]), encoding="utf-8") as fh:
                ws = json.load(fh)
            chunk = int(cap.get("chunk", 4))
            groups, cur = [], []
            for w in ws:                      # blocos de até N palavras, sem atravessar a troca de cena
                if cur and (len(cur) >= chunk or w.get("s") != cur[-1].get("s")):
                    groups.append(cur)
                    cur = []
                cur.append(w)
            if cur:
                groups.append(cur)
            out = []
            for k, g in enumerate(groups):
                end = g[-1]["t1"] + 0.25
                if k + 1 < len(groups):
                    end = min(end, groups[k + 1][0]["t0"])
                out += [{"w": w["w"], "t0": w["t0"], "t1": w["t1"], "chunk": k, "end": end} for w in g]
            return out
        if cap.get("srt"):
            txt = open(self.ctx.path(cap["srt"]), encoding="utf-8-sig").read()
            for blk in re.split(r"\n\s*\n", txt.strip()):
                m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", blk)
                if not m:
                    continue
                g = [int(x) for x in m.groups()]
                t0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                t1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                text = " ".join(blk.split("\n")[2:]) if blk.split("\n")[0].strip().isdigit() else " ".join(blk.split("\n")[1:])
                words.append(self.spread(text.split(), t0, t1, chunk_id=len(words)))
            return [w for chunk in words for w in chunk]
        for i, sc in enumerate(self.scenes):
            if sc.get("say"):
                st = self.starts[i]
                ws = sc["say"].split()
                chunk = int(cap.get("chunk", 4))
                groups = [ws[k:k + chunk] for k in range(0, len(ws), chunk)]
                d = float(sc.get("duration", 3)) - 0.25
                tot = sum(len(" ".join(g)) for g in groups) or 1
                t = st + 0.1
                for gi, g in enumerate(groups):
                    gd = d * len(" ".join(g)) / tot
                    words.append(self.spread(g, t, t + gd, chunk_id=(i, gi)))
                    t += gd
        return [w for chunk in words for w in chunk]

    @staticmethod
    def spread(ws, t0, t1, chunk_id):
        tot = sum(len(w) + 2 for w in ws) or 1
        out, t = [], t0
        for w in ws:
            d = (t1 - t0) * (len(w) + 2) / tot
            out.append({"w": w, "t0": t, "t1": t + d, "chunk": chunk_id, "end": t1})
            t += d
        return out

    def draw_captions(self, img, t):
        cap = self.s.get("captions", {"auto": True}) or {}
        cur = [w for w in self.words if w["t0"] <= t < w["end"]]
        if not cur:
            return
        chunk = cur[0]["chunk"]
        group = [w for w in self.words if w["chunk"] == chunk]
        size = int(cap.get("size", 66))
        f = self.ctx.font(size)
        upper = cap.get("upper", True)
        texts = [no_emoji(g["w"].upper() if upper else g["w"]) for g in group]
        fa = self.ctx.font(size * 1.08)
        widths = [(fa if g["t0"] <= t < g["t1"] else f).getlength(tx) for g, tx in zip(group, texts)]
        lines, line, lw = [], [], 0
        for k, tx in enumerate(texts):
            ww = widths[k]
            if line and lw + ww > W * 0.84:
                lines.append(line)
                line, lw = [], 0
            line.append(k)
            lw += ww + f.getlength(" ")
        lines.append(line)
        y = H * float(cap.get("y", 0.76))
        d = ImageDraw.Draw(img)
        if cap.get("style") == "box":             # tira de papel branca, palavra falada com marca vermelha
            sp = f.getlength(" ")
            for ln in lines:
                total = sum(widths[k] for k in ln) + sp * (len(ln) - 1)
                x = (W - total) / 2
                d.rectangle((x - 26, y - size * 0.18, x + total + 26, y + size * 1.12), fill=self.ctx.c(cap.get("box_color", "#F4EFE4")))
                for k in ln:
                    g = group[k]
                    active = g["t0"] <= t < g["t1"]
                    ff = fa if active else f
                    if active:
                        d.rectangle((x - 8, y - size * 0.06, x + widths[k] + 8, y + size * 1.02),
                                    fill=self.ctx.c(cap.get("mark", "#C73428")))
                    d.text((x, y), texts[k], font=ff, fill=(255, 255, 255, 255) if active else (27, 27, 27, 255))
                    x += widths[k] + sp
                y += size * 1.3
            return
        for ln in lines:
            total = sum(widths[k] for k in ln) + f.getlength(" ") * (len(ln) - 1)
            x = (W - total) / 2
            for k in ln:
                g = group[k]
                active = g["t0"] <= t < g["t1"]
                spoken = t >= g["t0"]
                col = self.ctx.c("accent") if active else (self.ctx.c("text") if spoken else self.ctx.c("text", 150))
                kws = [strip_word(k).lower() for k in cap.get("keywords", [])]
                kw = strip_word(g["w"]).lower()
                if kw in kws and spoken:          # palavras-chave sempre coloridas (azul/amarelo, estilo viral)
                    kc = cap.get("keyword_colors", ["#FFD700", "#3D8BFF"])
                    col = self.ctx.c(kc[kws.index(kw) % len(kc)])
                ff = fa if active else f
                dy = -size * 0.04 if active else 0
                d.text((x, y + dy), texts[k], font=ff, fill=col, stroke_width=7, stroke_fill=(0, 0, 0, 255))
                x += widths[k] + f.getlength(" ")
            y += size * 1.2

    # ---------- fundo
    def background(self, i, lt):
        sc = self.scenes[i]
        bg = sc.get("bg", {})
        if isinstance(bg, str):
            bg = {"color": bg}
        img = Image.new("RGBA", (W, H), self.ctx.c(bg.get("color", "bg")))
        style = bg.get("style")
        if style:
            img = self.styled_bg(style, bg, lt)
        if bg.get("image"):
            src = self.ctx.cache.get(("bgimg", bg["image"]))
            if src is None:
                src = cover(self.ctx.image(bg["image"]).convert("RGB"), int(W * 1.18), int(H * 1.18))
                if bg.get("blur"):
                    src = src.filter(ImageFilter.GaussianBlur(int(bg["blur"])))
                self.ctx.cache[("bgimg", bg["image"])] = src
            dur = float(sc.get("duration", 3))
            z = 1 + 0.15 * (lt / dur)
            if bg.get("kenburns", True) is False:
                z = 1.0
            cw, ch = int(src.width / z), int(src.height / z)
            px = float(bg.get("pan", 0)) * (src.width - cw) * (lt / dur)
            x, y = (src.width - cw) // 2 + int(px), (src.height - ch) // 2
            img = src.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR).convert("RGBA")
        elif bg.get("video"):
            img = media_frame(self.ctx, bg, W, H, lt, key="video").convert("RGBA")
            if bg.get("blur"):
                img = img.filter(ImageFilter.GaussianBlur(int(bg["blur"])))
        if bg.get("image") or bg.get("video"):
            dim = float(bg.get("dim", 0.45))
            key = ("vignette", dim)
            if key not in self.ctx.cache:
                yy, xx = np.mgrid[0:H, 0:W]
                r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.65)) ** 2)
                a = np.clip(dim * 255 * (0.55 + 0.9 * r ** 2), 0, 235).astype(np.uint8)
                v = np.zeros((H, W, 4), np.uint8)
                v[..., 3] = a
                self.ctx.cache[key] = Image.fromarray(v, "RGBA")
            img.alpha_composite(self.ctx.cache[key])
        if bg.get("grid"):
            key = ("grid",)
            if key not in self.ctx.cache:
                g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                gd = ImageDraw.Draw(g)
                for x in range(0, W, 54):
                    gd.line((x, 0, x, H), fill=(255, 255, 255, 30 if x % 270 else 55), width=2)
                for y in range(0, H, 54):
                    gd.line((0, y, W, y), fill=(255, 255, 255, 30 if y % 270 else 55), width=2)
                self.ctx.cache[key] = g
            img.alpha_composite(self.ctx.cache[key])
        return img

    def styled_bg(self, style, bg, lt):
        k = ("bgstyle", style, str(bg.get("colors")), str(bg.get("color")), bg.get("masthead"))
        if style in ("dots", "solid"):            # "dots": fundo claro pontilhado das telas de app (flat UI)
            if k not in self.ctx.cache:
                im = Image.new("RGBA", (W, H), self.ctx.c(bg.get("color", "#F5F3ED")))
                if style == "dots":
                    d = ImageDraw.Draw(im)
                    dot = self.ctx.c(bg.get("dot", "#000000"), int(bg.get("dot_alpha", 34)))
                    for y in range(22, H, 44):
                        for x in range(22, W, 44):
                            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=dot)
                self.ctx.cache[k] = im
            return self.ctx.cache[k].copy()
        if style in ("kraft", "cardstock", "lined", "newspaper"):
            if k not in self.ctx.cache:
                self.ctx.cache[k] = self.paper_bg(style, bg)
            return self.ctx.cache[k].copy()
        if style == "paper":                      # papel creme com meio-tom (estilo retrô/editorial)
            if k not in self.ctx.cache:
                base = np.full((H, W, 3), hex_to_rgb(bg.get("color", "#E9E2CF")), np.float32)
                base += np.random.default_rng(1).normal(0, 7, (H, W, 1))
                im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
                d = ImageDraw.Draw(im)
                for yy in range(0, 520, 26):
                    for xx in range(0, 520, 26):
                        r = max(0, 9 - (xx + yy) / 70)
                        if r > 0.5:
                            d.ellipse((W - xx - r, yy - r, W - xx + r, yy + r), fill=(30, 30, 30, 70))
                            d.ellipse((xx - r, H - yy - r, xx + r, H - yy + r), fill=(30, 30, 30, 70))
                self.ctx.cache[k] = im
            return self.ctx.cache[k].copy()
        if style == "neon":                       # preto com orbes de luz se movendo
            img = Image.new("RGBA", (W, H), self.ctx.c(bg.get("color", "#05060A")))
            if k not in self.ctx.cache:
                orb = Image.new("L", (700, 700), 0)
                ImageDraw.Draw(orb).ellipse((150, 150, 550, 550), fill=255)
                self.ctx.cache[k] = orb.filter(ImageFilter.GaussianBlur(110))
            orb = self.ctx.cache[k]
            cols = bg.get("colors", ["accent", "#7C3AED", "#06B6D4"])
            for n, c in enumerate(cols):
                cx = W * (0.5 + 0.38 * math.sin(lt * 0.5 + n * 2.1))
                cy = H * (0.5 + 0.35 * math.cos(lt * 0.4 + n * 1.7))
                layer = Image.new("RGBA", orb.size, self.ctx.c(c))
                layer.putalpha(orb.point(lambda v: int(v * 0.55)))
                paste(img, layer, cx - 350, cy - 350)
            return img
        # gradient
        c1, c2 = bg.get("colors", ["bg", "panel"])
        if k not in self.ctx.cache:
            a, b = np.array(self.ctx.c(c1)[:3], np.float32), np.array(self.ctx.c(c2)[:3], np.float32)
            t = np.linspace(0, 1, H)[:, None, None]
            arr = (a * (1 - t) + b * t).repeat(W, axis=1).astype(np.uint8)
            self.ctx.cache[k] = Image.fromarray(arr).convert("RGBA")
        return self.ctx.cache[k].copy()

    def paper_bg(self, style, bg):
        c = self.ctx.c
        if style == "kraft":                      # papel pardo com fibras
            return paper_texture(W, H, c(bg.get("color", "#B58B5B")), 3, fibers=True, strength=9)
        if style == "cardstock":                  # cartolina colorida (amarelo, azul, vermelho...)
            return paper_texture(W, H, c(bg.get("color", "#E8C547")), 5, strength=9)
        if style == "lined":                      # folha de caderno
            im = paper_texture(W, H, c(bg.get("color", "#F7F4EA")), 4, strength=5)
            d = ImageDraw.Draw(im)
            for y in range(220, H, 66):
                d.line((0, y, W, y), fill=(120, 160, 210, 150), width=3)
            d.line((150, 0, 150, H), fill=(220, 90, 90, 170), width=4)
            return im
        # newspaper: página de jornal com cabeçalho e colunas de texto
        im = paper_texture(W, H, c(bg.get("color", "#E9E3D3")), 6, strength=7)
        d = ImageDraw.Draw(im)
        ink = (34, 33, 32, 255)
        f = font_file(self.ctx, "serif", 96)
        d.text((W / 2, 120), bg.get("masthead", "O Diário de Hoje"), font=f, fill=ink, anchor="mm")
        d.line((50, 190, W - 50, 190), fill=ink, width=5)
        d.line((50, 202, W - 50, 202), fill=ink, width=2)
        fs = font_file(self.ctx, "serif", 28)
        d.text((W / 2, 232), bg.get("edition", "EDIÇÃO EXTRA"), font=fs, fill=ink, anchor="mm")
        d.line((50, 262, W - 50, 262), fill=ink, width=2)
        rng = random.Random(9)
        cols = 3
        cw = (W - 100 - 40 * (cols - 1)) / cols
        for ci in range(cols):
            x0 = 50 + ci * (cw + 40)
            y = 300
            while y < H - 40:
                if rng.random() < 0.06:
                    y += 50
                    continue
                ln = cw * (rng.uniform(0.55, 1.0) if rng.random() < 0.15 else 1.0)
                d.rectangle((x0, y, x0 + ln, y + 10), fill=(60, 58, 55, 110))
                y += 24
            if ci < cols - 1:
                d.line((x0 + cw + 20, 300, x0 + cw + 20, H - 40), fill=(60, 58, 55, 120), width=1)
        return im

    def camera(self, sc, img, lt):
        """Movimento de câmera na cena: "camera" (keyframes de zoom/posição) e "punch" (zoom seco em batidas)."""
        z, cx, cy = 1.0, 0.5, 0.5
        keys = sc.get("camera")
        if keys:
            keys = sorted(keys, key=lambda k: k["t"])
            if lt <= keys[0]["t"]:
                kf = keys[0]
                z, cx, cy = kf.get("zoom", 1), kf.get("x", 0.5), kf.get("y", 0.5)
            else:
                kf = keys[-1]
                z, cx, cy = kf.get("zoom", 1), kf.get("x", 0.5), kf.get("y", 0.5)
                for a, b in zip(keys, keys[1:]):
                    if a["t"] <= lt <= b["t"]:
                        e = ease_in_out((lt - a["t"]) / max(0.01, b["t"] - a["t"]))
                        z = a.get("zoom", 1) + (b.get("zoom", 1) - a.get("zoom", 1)) * e
                        cx = a.get("x", 0.5) + (b.get("x", 0.5) - a.get("x", 0.5)) * e
                        cy = a.get("y", 0.5) + (b.get("y", 0.5) - a.get("y", 0.5)) * e
                        break
        for pt in sc.get("punch", []):
            if 0 <= lt - pt < 0.35:
                z *= 1 + 0.09 * (1 - ease_out_cubic((lt - pt) / 0.35))
        if abs(z - 1) < 0.002:
            return img
        cw, ch = W / z, H / z
        x0 = min(max(0, cx * W - cw / 2), W - cw)
        y0 = min(max(0, cy * H - ch / 2), H - ch)
        return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

    def grain(self, img, t):
        k = ("grain", int(t * self.ctx.fps) % 4)
        if k not in self.ctx.cache:
            n = np.random.default_rng(k[1]).integers(0, 255, (H // 2, W // 2), dtype=np.uint8)
            g = Image.fromarray(n, "L").resize((W, H))
            layer = Image.new("RGBA", (W, H), (128, 128, 128, 0))
            layer.putalpha(g.point(lambda v: int(abs(v - 128) * 0.22)))
            self.ctx.cache[k] = layer
        img.alpha_composite(self.ctx.cache[k])
        return img

    # ---------- composição de uma cena
    def place(self, img, el, sprite, et, dur):
        enter = el.get("enter", DEFAULT_ENTER.get(el["type"], "pop"))
        if el["type"] in FULLSCREEN:
            cx, cy = W / 2, H / 2
        else:
            cx, cy = W * float(el.get("x", 0.5)), H * float(el.get("y", DEFAULT_Y.get(el["type"], 0.5)))
        alpha = 1.0
        until = el.get("until")
        end = float(until) if until is not None else dur
        if et > end - 0.18 and (until is not None or el.get("exit")):
            alpha = clamp((end - et) / 0.18)
        if alpha <= 0:
            return
        p = clamp(et / float(el.get("enter_time", 0.35)))
        dx = dy = 0
        sm = self.s.get("stopmotion")
        if sm and el.get("boil", True) and el["type"] not in FULLSCREEN:
            rnd = random.Random(hash((id(el), int(et * float(sm) + 0.5))))
            dx, dy = rnd.uniform(-3.5, 3.5), rnd.uniform(-3.5, 3.5)
        s = 1.0
        if enter == "pop":
            s = ease_out_back(p)
        elif enter == "zoom":
            s = 0.6 + 0.4 * ease_out_cubic(p)
            alpha *= clamp(p * 2)
        elif enter == "stamp":
            pp = clamp(et / 0.18)
            s = 2.2 - 1.2 * ease_out_cubic(pp)
            alpha *= clamp(pp * 3)
        elif enter == "slide_up":
            dy = (1 - ease_out_cubic(p)) * 180
            alpha *= clamp(p * 2)
        elif enter == "slide_down":
            dy = -(1 - ease_out_cubic(p)) * 180
            alpha *= clamp(p * 2)
        elif enter == "slide_left":
            dx = (1 - ease_out_cubic(p)) * W * 0.7
        elif enter == "slide_right":
            dx = -(1 - ease_out_cubic(p)) * W * 0.7
        elif enter == "fade":
            alpha *= p
        if s <= 0.02:
            return
        if abs(s - 1) > 0.01:
            sprite = sprite.resize((max(1, int(sprite.width * s)), max(1, int(sprite.height * s))), Image.BILINEAR)
        if alpha < 1:
            sprite = sprite.copy()
            sprite.putalpha(sprite.getchannel("A").point(lambda v: int(v * alpha)))
        paste(img, sprite, cx - sprite.width / 2 + dx, cy - sprite.height / 2 + dy)

    def render_scene(self, i, lt):
        sc = self.scenes[i]
        dur = float(sc.get("duration", 3))
        img = self.background(i, lt)
        shake = 0
        for el in sc.get("elements", []):
            et = lt - float(el.get("at", 0))
            if et < 0:
                continue
            sprite = RENDER[el["type"]](self.ctx, el, et)
            self.place(img, el, sprite, et, dur)
            if el["type"] == "stamp" and et < 0.35:
                shake = max(shake, (1 - et / 0.35) * 18)
        if shake:
            img = ImageChops.offset(img, int(math.sin(lt * 120) * shake), int(math.cos(lt * 95) * shake))
        return self.camera(sc, img, lt)

    def scene_end(self, i):
        if i not in self.end_cache:
            self.end_cache[i] = self.render_scene(i, float(self.scenes[i].get("duration", 3)) - 0.05)
        return self.end_cache[i]

    def transition(self, i, lt, cur):
        tr = self.scenes[i].get("transition", "cut")
        td = float(self.scenes[i].get("transition_duration", {"whip": 0.3, "flash": 0.25, "glitch": 0.3,
                                                                  "slide": 0.35, "fade": 0.35, "iris": 0.45,
                                                                  "swipe_up": 0.35, "zoom_in": 0.35}.get(tr, 0)))
        if i == 0 or tr == "cut" or lt >= td:
            return cur
        p = lt / td
        prev = self.scene_end(i - 1).copy()
        if tr == "whip":                         # zoom rápido com borrão de movimento
            if p < 0.5:
                e = p / 0.5
                frames = [prev.resize((int(W * (1 + 0.35 * e * k / 3)), int(H * (1 + 0.35 * e * k / 3))), Image.BILINEAR)
                          for k in range(1, 4)]
            else:
                e = 1 - (p - 0.5) / 0.5
                frames = [cur.resize((int(W * (1 + 0.35 * e * k / 3)), int(H * (1 + 0.35 * e * k / 3))), Image.BILINEAR)
                          for k in range(1, 4)]
            acc = None
            for fr in frames:
                c = fr.crop(((fr.width - W) // 2, (fr.height - H) // 2, (fr.width - W) // 2 + W, (fr.height - H) // 2 + H))
                acc = c if acc is None else Image.blend(acc, c, 0.5)
            return acc
        if tr == "flash":
            base = prev if p < 0.35 else cur
            a = p / 0.35 if p < 0.35 else 1 - (p - 0.35) / 0.65
            base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(235 * clamp(a)))))
            return base
        if tr == "glitch":
            base = np.array(prev if p < 0.5 else cur)
            k = 1 - abs(p - 0.5) * 2
            rnd = random.Random(int(lt * 1000) + i)
            for _ in range(12):
                y = rnd.randrange(0, H - 40)
                h = rnd.randrange(10, 140)
                base[y:y + h] = np.roll(base[y:y + h], int(rnd.uniform(-1, 1) * 150 * k), axis=1)
            sh = int(22 * k)
            base[..., 0] = np.roll(base[..., 0], sh, axis=1)
            base[..., 2] = np.roll(base[..., 2], -sh, axis=1)
            return Image.fromarray(base, "RGBA")
        if tr == "slide":
            e = ease_in_out(p)
            out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            paste(out, prev, -int(e * W), 0)
            paste(out, cur, int((1 - e) * W), 0)
            return out
        if tr == "fade":
            return Image.blend(prev, cur, ease_in_out(p))
        if tr == "iris":                        # círculo que abre revelando a cena nova
            r = ease_in_out(p) * math.hypot(W, H) / 2
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), fill=255)
            prev.paste(cur, (0, 0), m)
            return prev
        if tr == "swipe_up":                    # como passar o feed para cima
            e = ease_in_out(p)
            out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            paste(out, prev, 0, -int(e * H))
            paste(out, cur, 0, int((1 - e) * H))
            return out
        if tr == "zoom_in":                     # cena nova cresce do centro sobre a anterior
            e = ease_out_cubic(p)
            sc_ = 0.4 + 0.6 * e
            small = cur.resize((int(W * sc_), int(H * sc_)), Image.BILINEAR)
            prev.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(160 * e))))
            paste(prev, small, (W - small.width) / 2, (H - small.height) / 2)
            return prev
        return cur

    def frame(self, t):
        i = len(self.scenes) - 1
        for k, st in enumerate(self.starts):
            if t < st + float(self.scenes[k].get("duration", 3)):
                i = k
                break
        lt = t - self.starts[i]
        sm = self.s.get("stopmotion")
        if sm:                                    # stop-motion: imagem muda só 12x por segundo (legenda segue fluida)
            lt = math.floor(lt * float(sm) + 1e-6) / float(sm)
            key = (i, round(lt, 4))
            if getattr(self, "_sm_key", None) == key:
                img = self._sm_img.copy()
            else:
                img = self.transition(i, lt, self.render_scene(i, lt))
                self._sm_key, self._sm_img = key, img.copy()
        else:
            img = self.render_scene(i, lt)
            img = self.transition(i, lt, img)
        if self.s.get("grain"):
            img = self.grain(img, t)
        if self.scenes[i].get("captions", True):
            self.draw_captions(img, t)
        d = ImageDraw.Draw(img)
        if self.s.get("progress_bar", False):
            d.rectangle((0, 0, int(W * clamp(t / self.total)), 10), fill=self.ctx.c("accent"))
        hd = self.s.get("handle")
        if hd and self.s.get("handle_always", True) and self.scenes[i].get("handle", True):
            f = self.ctx.font(34, "body")
            d.text(((W - f.getlength(hd)) / 2, H - 120), hd, font=f, fill=(255, 255, 255, 200),
                   stroke_width=3, stroke_fill=(0, 0, 0, 160))
        return img.convert("RGB")

    # ---------- som
    def sfx_events(self):
        ev = []
        for i, sc in enumerate(self.scenes):
            st = self.starts[i]
            tr = sc.get("transition", "cut")
            if i > 0 and tr != "cut":
                ev.append(("whoosh" if tr != "glitch" else "glitch", st, 0.35))
            for el in sc.get("elements", []):
                t = st + float(el.get("at", 0))
                ty = el["type"]
                if ty == "stamp":
                    ev.append(("stamp", t + 0.12, 0.5))
                elif ty == "counter":
                    dur = float(el.get("dur", 1.4))
                    ev += [("tick", t + k * 0.07, 0.05) for k in range(int(dur / 0.07 * 0.8))]
                elif ty in ("comment",):
                    word = el.get("keyword", "QUERO")
                    ev += [("type", t + 0.3 + k * 0.09, 0.05) for k in range(len(word))]
                elif ty in ("flow", "timeline", "checklist"):
                    n = len(el.get("nodes", el.get("items", [])))
                    step = float(el.get("step", 0.7))
                    ev += [("pop", t + k * step, 0.15) for k in range(n)]
                elif ty == "chat":
                    ev += [("pop", t + k * float(el.get("step", 1.0)) + 0.45, 0.15) for k in range(len(el["messages"]))]
                elif ty in ("title", "pill", "image", "quote", "scoreboard"):
                    ev.append(("pop", t, 0.15))
                elif ty in ("split", "arrow", "reticle", "phone", "calendar"):
                    ev.append(("whoosh", t, 0.35))
                elif ty in ("sticker", "post", "video", "ring"):
                    ev.append(("pop", t, 0.15))
                elif ty == "collage":
                    ev += [("pop", t + k * float(el.get("step", 0.35)), 0.15) for k in range(len(el["items"]))]
                elif ty in ("icons", "pins"):
                    items = el.get("items", el.get("pins", []))
                    ev += [("pop", t + k * float(el.get("step", 0.35 if ty == "icons" else 0.5)), 0.15)
                           for k in range(len(items))]
                elif ty == "scribble":
                    ev.append(("scribble", t, float(el.get("dur", 0.45))))
                elif ty == "cutstrip":
                    dur = float(el.get("dur", 1.1))
                    ev += [("snip", t + k * 0.16, 0.08) for k in range(int(dur / 0.16))] + [("pop", t + dur, 0.15)]
                elif ty == "ransom":
                    n = len(el["text"].replace(" ", ""))
                    ev += [("tick", t + k * float(el.get("step", 0.06)), 0.05) for k in range(0, n, 2)]
        return ev

    def close(self):
        for r in list(self.readers.values()) + self.ctx.readers:
            r.close()


SFX = {
    "whoosh": "anoisesrc=d={d}:c=pink:a=0.6,highpass=f=600,lowpass=f=5000,afade=t=in:d={h},afade=t=out:st={h}:d={h},volume=0.6",
    "pop": "sine=f=900:d={d},afreqshift=shift=-500,afade=t=out:st=0.01:d={d},volume=0.35",
    "stamp": "anoisesrc=d={d}:c=brown:a=1,lowpass=f=200,afade=t=out:st=0.02:d={d},volume=4",
    "tick": "anoisesrc=d={d}:c=white:a=0.5,highpass=f=3000,afade=t=out:st=0.005:d={d},volume=0.6",
    "type": "anoisesrc=d={d}:c=white:a=0.6,bandpass=f=2500:w=1500,afade=t=out:st=0.005:d={d},volume=0.7",
    "glitch": "anoisesrc=d={d}:c=white:a=0.4,bandpass=f=1200:w=800,tremolo=f=30:d=0.9,volume=0.5",
    "snip": "anoisesrc=d={d}:c=white:a=0.8,highpass=f=2500,afade=t=out:st=0.005:d={d},volume=0.9",
    "scribble": "anoisesrc=d={d}:c=pink:a=0.5,bandpass=f=3500:w=2500,tremolo=f=14:d=0.7,afade=t=out:st={h}:d={h},volume=0.5",
}


def audio_args(r, story):
    inputs, chains, labels = [], [], []
    chains.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{r.total:.3f}[base]")
    labels.append("[base]")
    idx = 1
    narr = story.get("narration")
    if narr:
        npath = r.ctx.path(narr)
        if not os.path.exists(npath):
            die(f"narração não encontrada: {npath}")
        nd = probe(npath)["duration"]
        if nd > r.total + 0.3:
            print(f"AVISO: narração ({nd:.1f}s) é maior que o vídeo ({r.total:.1f}s) — aumente as durações das cenas.",
                  file=sys.stderr)
        inputs += ["-i", npath]
        chains.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                      f"adelay={int(float(story.get('narration_delay', 0)) * 1000)}:all=1,asplit=2[narr][narrsc]")
        idx += 1
        labels.append("[narr]")
    if story.get("music"):
        inputs += ["-stream_loop", "-1", "-i", r.ctx.path(story["music"])]
        vol = story.get("music_volume", 0.18 if narr else 0.6)
        chains.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol},atrim=0:{r.total:.3f},"
                      f"afade=t=out:st={max(0, r.total - 1.2):.3f}:d=1.2[mus0]")
        if narr:   # abaixa a música quando a voz entra
            chains.append("[mus0][narrsc]sidechaincompress=threshold=0.04:ratio=8:attack=15:release=350[mus]")
        else:
            chains.append("[mus0]anull[mus]")
        labels.append("[mus]")
    elif narr:
        chains.append("[narrsc]anullsink")
    for i, sc in enumerate(r.scenes):
        srcs = []
        bg = sc.get("bg") if isinstance(sc.get("bg"), dict) else {}
        if bg.get("video") and bg.get("audio"):
            srcs.append((bg["video"], bg, 0.0, float(sc.get("duration", 3))))
        for el in sc.get("elements", []):
            if el.get("audio") and el.get("src", "").lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".m4v")):
                at = float(el.get("at", 0))
                srcs.append((el["src"], el, at, float(el.get("until", sc.get("duration", 3))) - at))
        for src, conf, at, dur in srcs:
            inputs += ["-ss", f"{float(conf.get('start', 0)):.3f}", "-i", r.ctx.path(src)]
            ms = int((r.starts[i] + at) * 1000)
            sp = float(conf.get("speed", 1))
            chains.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atempo={min(2, max(0.5, sp))},"
                          f"atrim=0:{dur:.3f},afade=t=out:st={max(0, dur - 0.2):.3f}:d=0.2,"
                          f"volume={conf.get('volume', 1.0)},adelay={ms}|{ms}[clip{idx}]")
            labels.append(f"[clip{idx}]")
            idx += 1
    if story.get("sfx", True):
        for k, (kind, at, d) in enumerate(r.sfx_events()):
            src = SFX[kind].format(d=f"{d:.3f}", h=f"{d / 2:.3f}")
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
    ap.add_argument("--contact-sheet", metavar="PNG")
    args = ap.parse_args()
    with open(args.storyboard, encoding="utf-8") as fh:
        story = json.load(fh)
    r = Explainer(story, os.path.dirname(os.path.abspath(args.storyboard)))
    try:
        if args.preview_frame:
            r.frame(float(args.preview_frame[0])).save(args.preview_frame[1])
            print(f"OK -> {args.preview_frame[1]}")
            return
        if args.contact_sheet:
            times = []
            for i, sc in enumerate(r.scenes):
                d = float(sc.get("duration", 3))
                times += [r.starts[i] + d * 0.45, r.starts[i] + d - 0.15]
            thumbs = [r.frame(t).resize((216, 384)) for t in times]
            cols = min(8, len(thumbs))
            rows = math.ceil(len(thumbs) / cols)
            sheet = Image.new("RGB", (cols * 216, rows * 384), "black")
            for k, th in enumerate(thumbs):
                sheet.paste(th, ((k % cols) * 216, (k // cols) * 384))
            sheet.save(args.contact_sheet)
            print(f"OK -> {args.contact_sheet}")
            return
        require("ffmpeg")
        a_in, a_graph = audio_args(r, story)
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(r.ctx.fps), "-i", "-",
               *a_in, "-filter_complex", a_graph, "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k",
               "-t", f"{r.total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.output]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = int(round(r.total * r.ctx.fps))
        for k in range(n):
            proc.stdin.write(r.frame(k / r.ctx.fps).tobytes())
            if k % r.ctx.fps == 0:
                print(f"\rrenderizando {k}/{n}", end="", file=sys.stderr)
        proc.stdin.close()
        if proc.wait() != 0:
            die("ffmpeg falhou")
        print(f"\nOK -> {args.output} ({r.total:.1f}s)")
    finally:
        r.close()


if __name__ == "__main__":
    main()
