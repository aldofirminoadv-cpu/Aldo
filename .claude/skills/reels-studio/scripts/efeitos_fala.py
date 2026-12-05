#!/usr/bin/env python3
"""Efeitos para vídeo de fala (a pessoa falando para a câmera) — recorte automático da pessoa por IA local
(rembg) para pôr texto ATRÁS da cabeça, quebrar a moldura, capa de revista, contorno rabiscado etc.

  python3 efeitos_fala.py efeitos.json -o saida.mp4
  python3 efeitos_fala.py efeitos.json -o x --preview-frame 2.5 quadro.png
  python3 efeitos_fala.py efeitos.json -o x --contact-sheet folha.png

efeitos.json:
{
  "video": "fala.mp4",             # vertical ou horizontal (vira 1080x1920 por recorte central)
  "inicio": 0, "fim": 30,          # opcional: trecho
  "theme": "aldo",                 # cores da marca (marca/tema.json) — opcional
  "efeitos": [
    {"tipo": "texto_atras", "t": [0, 3], "texto": "SAÚDE"},
    {"tipo": "zoom", "t": [3, 4.5], "escala": 1.25},
    {"tipo": "legenda_gigante", "t": [5, 8], "pequeno": "isso é", "grande": "PRIORIDADE"}
  ],
  "legendas": {"srt": "legendas.srt", "destaques": ["saúde", "água"]}    # opcional
}
Tipos: texto_atras, capa_revista, holofote, rabisco, quebra_moldura, tela_dividida, pip, cartoes,
zoom, tremer, cinema, barra_prompt, legenda_gigante, rotulo, lista, selo, flash.
Detalhes e receitas: references/efeitos_fala.md
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import die, find_font, hex_to_rgb, require  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

W, H, FPS = 1080, 1920, 30
MW, MH = 288, 512                       # resolução da máscara (rápida; é ampliada depois)
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "reels-studio", "mascaras")
FONT_FILES = {
    "serif": ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
              "C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/timesbd.ttf"],
    "mono": ["/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "C:/Windows/Fonts/courbd.ttf"],
}
THEME = {"accent": "#0055FF", "amarelo": "#FFD700", "laranja": "#E25C38", "texto": "#111111",
         "claro": "#F5F3ED", "escuro": "#0E0F12", "verde": "#22C55E", "vermelho": "#E23B2A", "dourado": "#F2C14E"}
NEEDS_MASK = {"texto_atras", "capa_revista", "holofote", "rabisco", "quebra_moldura"}
LAYER = {"capa_revista": 0, "texto_atras": 1, "holofote": 1, "rabisco": 1, "quebra_moldura": 2, "tela_dividida": 2,
         "pip": 2, "cartoes": 3, "selo": 3, "zoom": 4, "tremer": 4, "cinema": 5, "flash": 6, "barra_prompt": 7,
         "legenda_gigante": 7, "rotulo": 7, "lista": 7}


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def back(x):
    x = min(1.0, max(0.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# =================================================================== contexto
class Ctx:
    def __init__(self, cfg, base):
        self.cfg, self.base = cfg, base
        th = dict(THEME)
        if cfg.get("theme") == "aldo":
            with open(os.path.join(SKILL, "marca", "tema.json"), encoding="utf-8") as fh:
                t = json.load(fh)
            th.update({"accent": t["azul"], "amarelo": t["verde"], "claro": t["claro"], "escuro": "#06223D"})
            self.head = os.path.join(SKILL, "marca", t["font"][6:])
            self.body = os.path.join(SKILL, "marca", t["font_body"][6:])
        else:
            self.head = find_font("Inter:style=Black")
            self.body = find_font("Inter:style=Bold")
        th.update(cfg.get("cores", {}))
        self.th, self._f = th, {}

    def c(self, name, a=255):
        v = self.th.get(name, name)
        return hex_to_rgb(v) + (a,) if isinstance(v, str) else tuple(v[:3]) + (a,)

    def font(self, size, kind="head"):
        key = (kind, int(size))
        if key not in self._f:
            if kind in FONT_FILES:
                path = next((p for p in FONT_FILES[kind] if os.path.exists(p)), self.head)
            else:
                path = self.head if kind == "head" else self.body
            self._f[key] = ImageFont.truetype(path, max(8, int(size)))
        return self._f[key]

    def fit(self, text, max_w, size, kind="head", min_size=30):
        while size > min_size and self.font(size, kind).getlength(text) > max_w:
            size -= 4
        return self.font(size, kind)

    def path(self, p):
        return p if os.path.isabs(p) else os.path.join(self.base, p)


def rounded(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def shadow(img, r=24, off=(0, 18), alpha=120):
    a = img.split()[3].point(lambda v: v * alpha // 255)
    pad = r * 3
    sh = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), a)
    sh = sh.filter(ImageFilter.GaussianBlur(r))
    sh.alpha_composite(img, (pad, pad))
    return sh, pad


def card(media, size, r=44, border=None):
    im = media.convert("RGBA").resize(size, Image.LANCZOS) if media.size != size else media.convert("RGBA")
    m = rounded(size, r)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    if border:
        ImageDraw.Draw(out).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, outline=border, width=3)
    return out


def dot_grid(color, dot=(0, 0, 0, 38), step=44):
    im = Image.new("RGBA", (W, H), color)
    d = ImageDraw.Draw(im)
    for y in range(step // 2, H, step):
        for x in range(step // 2, W, step):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=dot)
    return im


def fade(et, rem, a=0.25, b=0.2):
    return max(0.0, min(1.0, et / a if a else 1, rem / b if b else 1))


def with_alpha(img, k):
    if k >= 1:
        return img
    img = img.copy()
    img.putalpha(img.split()[3].point(lambda v: int(v * k)))
    return img


def person(canvas, mask):
    """Pessoa recortada (RGBA) a partir do quadro atual e da máscara."""
    p = canvas.convert("RGBA")
    p.putalpha(mask)
    return p


def head_box(mask):
    """Caixa aproximada da cabeça: topo da máscara até ~22% abaixo."""
    a = np.asarray(mask.resize((MW, MH)))
    ys, xs = np.nonzero(a > 128)
    if len(ys) < 50:
        return W // 2, int(H * 0.3), int(H * 0.2)
    top = ys.min()
    band = xs[ys < top + MH * 0.12]
    cx = int(band.mean() * W / MW) if len(band) else W // 2
    return cx, int(top * H / MH), int((top + MH * 0.14) * H / MH)


# =================================================================== efeitos
def fx_texto_atras(ctx, cv, mk, e, et, rem):
    """Palavra gigante entre o fundo e a pessoa (matéria de capa)."""
    text = e.get("texto", "TEXTO").upper() if e.get("maiusculas", True) else e.get("texto", "")
    f = ctx.fit(text, W * float(e.get("largura", 0.94)), int(e.get("tamanho", 330)), e.get("fonte", "head"))
    k = ease(et / 0.35)
    col = ctx.c(e.get("cor", "#FFFFFF"), int(255 * fade(et, rem, 0.2, 0.25)))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = H * float(e.get("y", 0.24)) + (1 - k) * 80
    lines = text.split("\\n") if "\\n" in text else text.split("\n")
    lh = f.size * 1.0
    for i, ln in enumerate(lines):
        d.text((W / 2, y + i * lh), ln, font=f, fill=col, anchor="mm")
    if e.get("sombra", True):
        dark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dark.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.5))
        cv.alpha_composite(dark)
    cv.alpha_composite(layer)
    cv.alpha_composite(person(ctx.frame, mk))
    return cv


def barcode(w, h, seed=7):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w + 24, h + 44), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    x = 12
    while x < w + 6:
        bw = int(rng.integers(2, 7))
        if rng.random() > 0.4:
            d.rectangle((x, 10, x + bw - 1, h + 6), fill=(0, 0, 0, 255))
        x += bw + int(rng.integers(1, 4))
    d.text((im.width // 2, h + 26), "7 891234 567890", fill=(0, 0, 0, 255),
           font=ImageFont.load_default(), anchor="mm")
    return im


def fx_capa_revista(ctx, cv, mk, e, et, rem):
    """Vídeo P&B + cabeçalho de revista + palavra serifada gigante atrás da cabeça + código de barras."""
    gray = cv.convert("L").point(lambda v: min(255, int((v - 128) * 1.15 + 128)))
    base = Image.merge("RGBA", (gray, gray, gray, Image.new("L", (W, H), 255)))
    word = e.get("palavra", "CAPA").upper()
    f = ctx.fit(word, W * 0.96, 360, "serif")
    k = ease(et / 0.4)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((W / 2, H * float(e.get("y", 0.2)) + (1 - k) * 60), word, font=f, anchor="mm",
           fill=ctx.c(e.get("cor", "#FFFFFF"), int(255 * k)))
    base.alpha_composite(lay)
    pg = person(Image.merge("RGB", (gray, gray, gray)), mk)
    base.alpha_composite(pg)
    d = ImageDraw.Draw(base)
    top = e.get("cabecalho", "A EDIÇÃO ESPECIAL").upper()
    fh = ctx.font(40, "serif")
    d.line((60, 92, W - 60, 92), fill=(255, 255, 255, 230), width=3)
    d.text((W / 2, 128), top, font=fh, anchor="mm", fill=(255, 255, 255, 255))
    d.line((60, 166, W - 60, 166), fill=(255, 255, 255, 230), width=3)
    fs = ctx.font(26, "body")
    d.text((60, 196), e.get("edicao", "EDIÇÃO Nº 1"), font=fs, fill=(255, 255, 255, 220))
    d.text((W - 60, 196), e.get("data", ""), font=fs, fill=(255, 255, 255, 220), anchor="ra")
    if e.get("chamada"):
        fc = ctx.fit(e["chamada"], W * 0.5, 54, "head")
        d.text((60, H * 0.66), e["chamada"], font=fc, fill=ctx.c(e.get("cor_chamada", "amarelo")),
               stroke_width=3, stroke_fill=(0, 0, 0, 255))
    if e.get("codigo_barras", True):
        base.alpha_composite(barcode(210, 90), (60, H - 330))
    return base


def fx_holofote(ctx, cv, mk, e, et, rem):
    """Fundo escurecido com vinheta funda, cone de luz vindo de cima e texto dourado com brilho."""
    k = fade(et, rem, 0.35, 0.3)
    arr = np.asarray(cv.convert("RGB"), np.float32)
    yy, xx = np.mgrid[0:H:4, 0:W:4]
    cx = W / 2
    cone = np.clip(1 - np.abs(xx - cx) / (80 + yy * 0.42), 0, 1) * np.clip(1 - yy / (H * 0.95), 0, 1)
    vig = np.clip(1 - (((xx - cx) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.6)) ** 2), 0, 1)
    light = 0.22 + 0.55 * vig + 0.55 * cone
    light = np.asarray(Image.fromarray((np.clip(light, 0, 1.3) / 1.3 * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                       np.float32) / 255 * 1.3
    out = arr * (1 - k + k * light[..., None])
    warm = np.array([1.06, 0.98, 0.86], np.float32)
    out = out * (1 - k + k * warm)
    cv = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    text = e.get("texto")
    if text:
        f = ctx.fit(text.upper(), W * 0.9, int(e.get("tamanho", 230)), "serif")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        y = H * float(e.get("y", 0.22))
        ImageDraw.Draw(lay).text((W / 2, y), text.upper(), font=f, anchor="mm", fill=ctx.c(e.get("cor", "dourado")))
        glow = lay.filter(ImageFilter.GaussianBlur(26))
        cv.alpha_composite(with_alpha(glow, k))
        cv.alpha_composite(with_alpha(lay, ease(et / 0.5)))
        if e.get("atras", True):
            p = person(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), mk)
            cv.alpha_composite(p)
    return cv


def fx_rabisco(ctx, cv, mk, e, et, rem):
    """Contorno branco desenhado à mão em volta da pessoa, tremendo a 12 qps."""
    tick = int(et * 12)
    rng = np.random.default_rng(tick * 7 + 3)
    small = mk.resize((MW, MH), Image.BILINEAR).point(lambda v: 255 if v > 120 else 0)
    gap = int(e.get("distancia", 5))
    grow = small.filter(ImageFilter.MaxFilter(gap * 2 + 1 + 2 * int(rng.integers(0, 2))))
    inner = small.filter(ImageFilter.MaxFilter(max(3, (gap - 2) * 2 + 1)))
    edge = np.asarray(grow, np.int16) - np.asarray(inner, np.int16)
    edge = np.roll(edge, (int(rng.integers(-2, 3)), int(rng.integers(-2, 3))), (0, 1))
    line = Image.fromarray(np.clip(edge, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    line = line.point(lambda v: 255 if v > 70 else 0)
    if et < 0.6:                                    # desenha de cima para baixo
        cut = int(H * ease(et / 0.6))
        line.paste(0, (0, cut, W, H))
    col = Image.new("RGBA", (W, H), ctx.c(e.get("cor", "#FFFFFF")))
    col.putalpha(line.point(lambda v: int(v * fade(et, rem, 0.01, 0.2))))
    cv.alpha_composite(col)
    return cv


def fx_quebra_moldura(ctx, cv, mk, e, et, rem):
    """Vídeo num cartão arredondado sobre fundo pontilhado; a cabeça sai por cima da moldura."""
    k = back(et / 0.45)
    bg = dot_grid(ctx.c(e.get("fundo", "claro")))
    s = float(e.get("escala", 0.78)) * (0.92 + 0.08 * k)
    sw, sh = int(W * s), int(H * s)
    frame = cv.convert("RGBA").resize((sw, sh), Image.BILINEAR)
    if "corte_topo" in e:
        cut = int(sh * float(e["corte_topo"]))
    else:                                              # automático: o cartão começa no meio da cabeça
        _, ht, hb = head_box(mk)
        cut = int((ht + (hb - ht) * 0.55) * s)
    ox = (W - sw) // 2
    oy = int(H * float(e.get("topo", 0.34))) - cut      # topo do cartão nessa altura da tela
    crd = card(frame.crop((0, cut, sw, sh)), (sw, sh - cut), 48)
    shd, pad = shadow(crd, 26, (0, 22), 110)
    bg.alpha_composite(shd, (ox - pad, oy + cut - pad))
    pm = mk.resize((sw, sh), Image.BILINEAR)
    pm.paste(0, (0, cut + 40, sw, sh))                  # só a parte que escapa por cima
    bg.alpha_composite(person(frame, pm), (ox, oy))
    if e.get("titulo"):
        f = ctx.fit(e["titulo"], W * 0.86, 84)
        ImageDraw.Draw(bg).text((W / 2, max(110, oy - 10)), e["titulo"], font=f, anchor="md", fill=ctx.c("texto"))
    return bg


def fx_tela_dividida(ctx, cv, mk, e, et, rem):
    """Metade de cima: fundo pontilhado + título + gráfico de barras crescendo. Embaixo: o vídeo em cartão."""
    bg = dot_grid(ctx.c(e.get("fundo", "claro")))
    d = ImageDraw.Draw(bg)
    title = e.get("titulo", "")
    if title:
        f = ctx.fit(title, W * 0.88, 76)
        d.text((W / 2, 150), title, font=f, anchor="mm", fill=ctx.c("texto"))
    data = e.get("dados", [["A", 30], ["B", 60], ["C", 90]])
    mx = max(v for _, v in data) or 1
    x0, x1, yb, top = 110, W - 110, 820, 280
    bw = (x1 - x0) / len(data)
    fl, fv = ctx.font(34, "body"), ctx.font(44)
    for i, (lab, v) in enumerate(data):
        g = ease((et - 0.15 * i) / 0.6)
        h = (yb - top) * v / mx * g
        bx = x0 + i * bw + bw * 0.16
        col = ctx.c("accent") if i == len(data) - 1 else ctx.c("#C9D3E6")
        d.rounded_rectangle((bx, yb - h, bx + bw * 0.68, yb), 18, fill=col)
        d.text((bx + bw * 0.34, yb + 40), str(lab), font=fl, anchor="mm", fill=ctx.c("texto"))
        if g > 0.3:
            fmt = e.get("formato", "{}")
            d.text((bx + bw * 0.34, yb - h - 34), fmt.format(int(v * g)), font=fv, anchor="mm", fill=ctx.c("texto"))
    cw, ch = int(W * 0.88), int(H * 0.47)
    src = cv.convert("RGBA")
    sc = cw / W
    fr = src.resize((cw, int(H * sc)), Image.BILINEAR)
    cy = int(fr.height * float(e.get("foco", 0.5)) - ch / 2)
    cy = max(0, min(fr.height - ch, cy))
    crd = card(fr.crop((0, cy, cw, cy + ch)), (cw, ch), 44)
    shd, pad = shadow(crd)
    yy = int(H - ch - 70 + (1 - back(et / 0.5)) * 300)
    bg.alpha_composite(shd, ((W - cw) // 2 - pad, yy - pad))
    return bg


def fx_pip(ctx, cv, mk, e, et, rem):
    """Fundo escuro e o vídeo num cartão vertical flutuando (quadro dentro do quadro)."""
    bg = Image.new("RGBA", (W, H), ctx.c(e.get("fundo", "escuro")))
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 90):
        d.line((x, 0, x, H), fill=(255, 255, 255, 10))
    for y in range(0, H, 90):
        d.line((0, y, W, y), fill=(255, 255, 255, 10))
    s = float(e.get("escala", 0.62)) * (0.85 + 0.15 * back(et / 0.4))
    sw, sh = int(W * s), int(H * s)
    crd = card(cv.convert("RGBA").resize((sw, sh), Image.BILINEAR), (sw, sh), 40, (255, 255, 255, 60))
    shd, pad = shadow(crd, 30, (0, 26), 160)
    bob = math.sin(et * 2.2) * 8
    x = int(W * float(e.get("x", 0.5)) - sw / 2)
    y = int(H * float(e.get("y", 0.56)) - sh / 2 + bob)
    bg.alpha_composite(shd, (x - pad, y - pad))
    if e.get("titulo"):
        f = ctx.fit(e["titulo"], W * 0.86, 78)
        d.text((W / 2, y - 60), e["titulo"], font=f, anchor="md", fill=(255, 255, 255, 255))
    return bg


def glass(ctx, cv, box, r=34, alpha=0.38, light=True):
    """Cartão de vidro: desfoca o que está atrás, véu branco translúcido e borda de 1-2 px."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 10 or y1 - y0 < 10:
        return
    region = cv.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(22))
    veil = Image.new("RGBA", region.size, (255, 255, 255, int(255 * alpha)) if light else (10, 12, 18, int(255 * alpha)))
    region.alpha_composite(veil)
    m = rounded(region.size, r)
    cv.paste(region, (x0, y0), m)
    ImageDraw.Draw(cv).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), r, outline=(255, 255, 255, 150), width=2)


def fx_cartoes(ctx, cv, mk, e, et, rem):
    """Cartões de número (vidro ou sólidos) flutuando sobre os ombros, entrando em sequência."""
    items = e.get("itens", [{"valor": "1.204", "rotulo": "atendimentos"}])
    pos = e.get("posicoes") or [(0.24, 0.5), (0.76, 0.44), (0.27, 0.66), (0.73, 0.62)]
    style = e.get("estilo", "vidro")
    fv, fl = ctx.font(70), ctx.font(30, "body")
    for i, it in enumerate(items):
        k = back((et - 0.22 * i) / 0.4)
        if k <= 0:
            continue
        a = fade(et - 0.22 * i, rem, 0.2, 0.25)
        px, py = pos[i % len(pos)]
        cw = max(fv.getlength(str(it["valor"])), fl.getlength(it.get("rotulo", ""))) + 80
        ch = 170
        s = 0.6 + 0.4 * k
        cx, cy = W * px, H * py + math.sin(et * 2 + i) * 10
        box = (cx - cw * s / 2, cy - ch * s / 2, cx + cw * s / 2, cy + ch * s / 2)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if style == "vidro":
            glass(ctx, cv, box, 30, 0.34 * a + 0.04)
        else:
            sh = Image.new("RGBA", (int(cw * s), int(ch * s)), ctx.c("#FFFFFF"))
            crd, pad = shadow(card(sh, sh.size, 30), 18, (0, 12), 90)
            cv.alpha_composite(with_alpha(crd, a), (int(box[0]) - pad, int(box[1]) - pad))
        d = ImageDraw.Draw(lay)
        tc = ctx.c(it.get("cor", "#FFFFFF" if style == "vidro" else "texto"), int(255 * a))
        d.text((cx, cy - 14 * s), str(it["valor"]), font=ctx.font(70 * s), anchor="mm", fill=tc,
               stroke_width=2 if style == "vidro" else 0, stroke_fill=(0, 0, 0, int(90 * a)))
        d.text((cx, cy + 46 * s), it.get("rotulo", ""), font=ctx.font(30 * s, "body"), anchor="mm",
               fill=tc[:3] + (int(220 * a),))
        cv.alpha_composite(lay)
    return cv


def fx_zoom(ctx, cv, mk, e, et, rem):
    """Zoom digital em soco (modo "soco") ou zoom que atravessa a tela com flash (modo "atravessa")."""
    mode = e.get("modo", "soco")
    z = float(e.get("escala", 1.25))
    if mode == "atravessa":
        p = min(1, et / max(0.05, et + rem))
        s = 1 + (z * 3 - 1) * p ** 2.4
    else:
        s = 1 + (z - 1) * ease(et / 0.12) if rem > 0.12 else 1 + (z - 1) * ease(rem / 0.12)
    cx, cy = W * float(e.get("cx", 0.5)), H * float(e.get("cy", 0.35))
    if e.get("cy") is None and mk is not None:
        hx, ht, hb = head_box(mk)
        cx, cy = hx, (ht + hb) / 2
    nw, nh = W / s, H / s
    x0 = min(max(0, cx - nw / 2), W - nw)
    y0 = min(max(0, cy - nh / 2), H - nh)
    out = cv.crop((int(x0), int(y0), int(x0 + nw), int(y0 + nh))).resize((W, H), Image.BILINEAR)
    if mode == "atravessa" and rem < 0.1:
        out.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - rem / 0.1)))))
    return out


def fx_tremer(ctx, cv, mk, e, et, rem):
    """Tremida de câmera que vai sumindo (impacto)."""
    amp = float(e.get("forca", 26)) * max(0, 1 - et / max(0.1, et + rem))
    rng = np.random.default_rng(int(et * 60))
    dx, dy = rng.integers(-1, 2) * amp, rng.integers(-1, 2) * amp
    out = cv.resize((int(W * 1.04), int(H * 1.04)), Image.BILINEAR)
    return out.crop((int(W * 0.02 + dx), int(H * 0.02 + dy), int(W * 0.02 + dx) + W, int(H * 0.02 + dy) + H))


def fx_cinema(ctx, cv, mk, e, et, rem):
    """Cor de cinema (sombras azul-petróleo, pele alaranjada) + tarjas pretas entrando."""
    k = fade(et, rem, 0.3, 0.3)
    a = np.asarray(cv.convert("RGB"), np.float32) / 255
    lum = a.mean(2, keepdims=True)
    teal = np.array([0.0, 0.12, 0.16], np.float32)
    orange = np.array([0.12, 0.05, -0.06], np.float32)
    g = a + (1 - lum) * teal * 0.9 * (lum < 0.5) + lum * orange * (lum >= 0.35)
    g = (g - 0.5) * 1.12 + 0.5
    out = a * (1 - k) + np.clip(g, 0, 1) * k
    cv = Image.fromarray((out * 255).astype(np.uint8)).convert("RGBA")
    bar = int(H * float(e.get("tarjas", 0.13)) * ease(et / 0.4) * (1 if rem > 0.3 else ease(rem / 0.3)))
    if bar > 0:
        d = ImageDraw.Draw(cv)
        d.rectangle((0, 0, W, bar), fill=(0, 0, 0, 255))
        d.rectangle((0, H - bar, W, H), fill=(0, 0, 0, 255))
        if e.get("texto") and bar > 80:
            d.text((W / 2, H - bar / 2), e["texto"], font=ctx.font(40, "serif"), anchor="mm", fill=(235, 235, 235, 255))
    return cv


def fx_flash(ctx, cv, mk, e, et, rem):
    """Clarão branco curto (corte de impacto)."""
    a = max(0.0, 1 - et / max(0.05, et + rem))
    cv.alpha_composite(Image.new("RGBA", (W, H), ctx.c(e.get("cor", "#FFFFFF"), int(255 * a))))
    return cv


def fx_barra_prompt(ctx, cv, mk, e, et, rem):
    """Barra de pedido (estilo assistente) digitando a frase, com botão de enviar que pulsa no fim."""
    text = e.get("texto", "Digite aqui")
    k = back(et / 0.35)
    bw, bh = int(W * 0.88), 132
    x, y = (W - bw) // 2, int(H * float(e.get("y", 0.8)) + (1 - k) * 200)
    bar = Image.new("RGBA", (bw, bh), (255, 255, 255, 255))
    d = ImageDraw.Draw(bar)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), bh // 2, outline=(220, 220, 228, 255), width=3)
    n = int(len(text) * min(1, max(0, (et - 0.3) / max(0.3, float(e.get("digitar", 1.6))))))
    f = ctx.fit(text, bw - 230, 44, "body")
    typed = text[:n]
    cursor = "|" if int(et * 2.5) % 2 == 0 and n < len(text) else ""
    d.text((54, bh / 2), typed + cursor if typed else (e.get("placeholder", "Pergunte qualquer coisa") if n == 0 else ""),
           font=f, anchor="lm", fill=(17, 17, 17, 255) if typed else (150, 150, 160, 255))
    done = n >= len(text)
    pulse = 1 + (0.12 * math.sin((et - 2) * 10) if done else 0)
    r = int(42 * pulse)
    bx, by = bw - 72, bh // 2
    d.ellipse((bx - r, by - r, bx + r, by + r), fill=ctx.c("accent") if done else (200, 200, 210, 255))
    d.polygon([(bx - 14, by + 4), (bx, by - 14), (bx + 14, by + 4)], fill=(255, 255, 255, 255))
    d.line((bx, by - 10, bx, by + 16), fill=(255, 255, 255, 255), width=7)
    m = rounded((bw, bh), bh // 2)
    bar.putalpha(m)
    shd, pad = shadow(bar, 22, (0, 14), 100)
    cv.alpha_composite(with_alpha(shd, fade(et, rem, 0.01, 0.2)), (x - pad, y - pad))
    return cv


def fx_legenda_gigante(ctx, cv, mk, e, et, rem):
    """Caixa clara arredondada: palavra pequena colorida em cima e palavra serifada GIGANTE embaixo."""
    small, big = e.get("pequeno", ""), e.get("grande", "").upper()
    fs = ctx.font(46, "body")
    fb = ctx.fit(big, W * 0.8, 170, e.get("fonte", "serif"))
    bw = int(max(fs.getlength(small), fb.getlength(big)) + 110)
    bh = int(fb.size * 1.15 + (70 if small else 0) + 50)
    k = back(et / 0.35)
    box = Image.new("RGBA", (bw, bh), ctx.c(e.get("caixa", "#F5F5F7"), 245))
    d = ImageDraw.Draw(box)
    yy = 30
    if small:
        d.text((bw / 2, yy + 30), small, font=fs, anchor="mm", fill=ctx.c("accent"))
        yy += 70
    d.text((bw / 2, yy + fb.size * 0.55), big, font=fb, anchor="mm", fill=ctx.c("texto"))
    box.putalpha(rounded((bw, bh), 40))
    s = 0.7 + 0.3 * k
    box = box.resize((max(1, int(bw * s)), max(1, int(bh * s))), Image.BILINEAR)
    shd, pad = shadow(box, 20, (0, 14), 90)
    cv.alpha_composite(with_alpha(shd, fade(et, rem, 0.05, 0.2)),
                       (int(W / 2 - box.width / 2) - pad, int(H * float(e.get("y", 0.7)) - box.height / 2) - pad))
    return cv


def fx_rotulo(ctx, cv, mk, e, et, rem):
    """Etiqueta numerada no canto ("01/17  ÓRBITA") — para vídeos de lista ou antes × depois."""
    text = e.get("texto", "01  EFEITO")
    f = ctx.font(42)
    w = int(f.getlength(text) + 60)
    k = ease(et / 0.25)
    x = int(48 - (1 - k) * (w + 60))
    y = int(H * float(e.get("y", 0.07)))
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle((x, y, x + w, y + 78), 18, fill=ctx.c(e.get("cor", "#FBBF24"), int(255 * fade(et, rem, 0.01, 0.2))))
    d.text((x + 30, y + 39), text, font=f, anchor="lm", fill=ctx.c("#111111", int(255 * fade(et, rem, 0.01, 0.2))))
    return cv


def fx_lista(ctx, cv, mk, e, et, rem):
    """Lista lateral ("NESTE VÍDEO") que vai riscando/marcando cada item conforme o tempo."""
    items = e.get("itens", [])
    marks = e.get("marcar_em", [])
    title = e.get("titulo", "NESTE VÍDEO")
    f, ft = ctx.font(34, "body"), ctx.font(30)
    w = int(max([f.getlength(i) for i in items] + [ft.getlength(title)]) + 120)
    h = 90 + 62 * len(items)
    x = int(W - w - 40 + (1 - ease(et / 0.3)) * (w + 60))
    y = int(H * float(e.get("y", 0.2)))
    glass(ctx, cv, (x, y, x + w, y + h), 28, 0.3, light=False)
    d = ImageDraw.Draw(cv)
    d.text((x + 30, y + 44), title, font=ft, anchor="lm", fill=ctx.c("amarelo"))
    for i, it in enumerate(items):
        yy = y + 100 + i * 62
        done = i < len(marks) and et >= marks[i]
        d.rounded_rectangle((x + 30, yy - 18, x + 66, yy + 18), 8, outline=(255, 255, 255, 200), width=3,
                            fill=ctx.c("verde") if done else None)
        if done:
            d.line((x + 37, yy, x + 46, yy + 10, x + 60, yy - 10), fill=(255, 255, 255, 255), width=5)
        d.text((x + 84, yy), it, font=f, anchor="lm", fill=(255, 255, 255, 140 if done else 255))
        if done:
            d.line((x + 84, yy + 2, x + 84 + f.getlength(it), yy + 2), fill=(255, 255, 255, 200), width=3)
    return cv


def fx_selo(ctx, cv, mk, e, et, rem):
    """Selo/carimbo girado que cai com batida ("FICA", "VERDADE", "APROVADO")."""
    text = e.get("texto", "FICA").upper()
    f = ctx.font(int(e.get("tamanho", 120)))
    tw = f.getlength(text)
    im = Image.new("RGBA", (int(tw + 120), int(f.size * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = ctx.c(e.get("cor", "vermelho"))
    d.rounded_rectangle((8, 8, im.width - 8, im.height - 8), 24, outline=col, width=12)
    d.text((im.width / 2, im.height / 2), text, font=f, anchor="mm", fill=col)
    k = et / 0.22
    s = 1.0 if k >= 1 else 2.4 - 1.4 * ease(k)
    im = im.rotate(float(e.get("giro", -12)), expand=True, resample=Image.BICUBIC)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    cv.alpha_composite(with_alpha(im, min(1, k) * fade(et, rem, 0.01, 0.2)),
                       (int(W * float(e.get("x", 0.5)) - im.width / 2), int(H * float(e.get("y", 0.62)) - im.height / 2)))
    return cv


FX = {k[3:]: v for k, v in globals().items() if k.startswith("fx_")}


# =================================================================== legendas (estilo viral)
def parse_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    out = []
    for blk in re.split(r"\n\s*\n", txt.strip()):
        lines = blk.strip().splitlines()
        if len(lines) < 2:
            continue
        tl = next((ln for ln in lines if "-->" in ln), None)
        if not tl:
            continue
        def ts(s):
            h, m, rest = s.strip().replace(",", ".").split(":")
            return int(h) * 3600 + int(m) * 60 + float(rest)
        a, b = tl.split("-->")
        text = " ".join(lines[lines.index(tl) + 1:])
        out.append((ts(a), ts(b), text))
    return out


def build_words(cfg, ctx, start):
    cap = cfg.get("legendas")
    if not cap:
        return []
    words = []
    if cap.get("words"):                                 # saída de narrate.py
        data = json.load(open(ctx.path(cap["words"]), encoding="utf-8"))
        data = data.get("words", data) if isinstance(data, dict) else data
        chunk, cnt = 0, 0
        for w in data:
            words.append({"w": w["w"] if "w" in w else w["word"], "t0": w["t0"] if "t0" in w else w["start"],
                          "t1": w["t1"] if "t1" in w else w["end"], "chunk": chunk})
            cnt += 1
            if cnt >= 3 or str(words[-1]["w"]).endswith((".", "!", "?", ",")):
                chunk, cnt = chunk + 1, 0
    elif cap.get("srt"):
        for ci, (a, b, text) in enumerate(parse_srt(ctx.path(cap["srt"]))):
            ws = text.split()
            tot = sum(len(x) + 2 for x in ws)
            t = a
            for x in ws:
                dt = (b - a) * (len(x) + 2) / tot
                words.append({"w": x, "t0": t, "t1": t + dt, "chunk": ci})
                t += dt
    for w in words:
        w["t0"] -= start
        w["t1"] -= start
    ends = {}
    for w in words:
        ends[w["chunk"]] = max(ends.get(w["chunk"], 0), w["t1"])
    for w in words:
        w["end"] = ends[w["chunk"]]
    return words


def draw_captions(ctx, cv, words, t, cap):
    cur = [w for w in words if w["t0"] <= t < w["end"]]
    if not cur:
        return
    group = [w for w in words if w["chunk"] == cur[0]["chunk"]]
    size = int(cap.get("tamanho", 72))
    hl = [strip(x).lower() for x in cap.get("destaques", [])]
    hl_cols = [ctx.c(c) for c in cap.get("cores_destaque", ["accent", "amarelo"])]
    style = cap.get("estilo", "contorno")          # contorno (branco com borda) | claro (preto em fundo claro)
    f = ctx.font(size)
    texts = [g["w"].upper() if cap.get("maiusculas", True) else g["w"] for g in group]
    sp = f.getlength(" ")
    fa = ctx.font(size * 1.08)
    widths = [(fa if g["t0"] <= t < g["t1"] else f).getlength(x) for g, x in zip(group, texts)]
    lines, ln, lw = [], [], 0
    for k, wd in enumerate(widths):
        if ln and lw + wd > W * 0.84:
            lines.append(ln)
            ln, lw = [], 0
        ln.append(k)
        lw += wd + sp
    lines.append(ln)
    y = H * float(cap.get("y", 0.72))
    d = ImageDraw.Draw(cv)
    for ln in lines:
        total = sum(widths[k] for k in ln) + sp * (len(ln) - 1)
        x = (W - total) / 2
        if style == "claro":
            d.rounded_rectangle((x - 30, y - size * 0.2, x + total + 30, y + size * 1.15), 22, fill=(255, 255, 255, 240))
        for k in ln:
            g = group[k]
            active = g["t0"] <= t < g["t1"]
            key = strip(g["w"]).lower()
            if key in hl:
                col = hl_cols[hl.index(key) % len(hl_cols)]
            else:
                col = (17, 17, 17, 255) if style == "claro" else (255, 255, 255, 255)
            ff = fa if active else f
            if style == "claro":
                d.text((x, y - (size * 0.04 if active else 0)), texts[k], font=ff, fill=col)
            else:
                d.text((x, y - (size * 0.04 if active else 0)), texts[k], font=ff, fill=col,
                       stroke_width=8, stroke_fill=(0, 0, 0, 255))
            x += widths[k] + sp
        y += size * 1.25


def strip(w):
    return re.sub(r"[^\wÀ-ÿ]", "", w)


# =================================================================== vídeo e máscaras
def reader(path, start, dur, w, h, fps):
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path, "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    p.wait()


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def compute_masks(path, start, dur, windows, mfps, model):
    st = os.stat(path)
    key = hashlib.md5(f"{os.path.abspath(path)}|{st.st_size}|{st.st_mtime}|{start}|{dur}|{mfps}|{model}|{windows}".encode()).hexdigest()
    os.makedirs(CACHE, exist_ok=True)
    cpath = os.path.join(CACHE, key + ".npz")
    if os.path.exists(cpath):
        return np.load(cpath)["m"]
    try:
        from rembg import new_session, remove
    except ImportError:
        die("Efeitos com recorte da pessoa precisam do rembg: pip install \"rembg[cpu]\"")
    sess = new_session(model)
    total = int(dur * mfps) + 2
    masks = np.zeros((total, MH, MW), np.uint8)
    done = 0
    for i, fr in enumerate(reader(path, start, dur, MW, MH, mfps)):
        t = i / mfps
        if any(a - 0.3 <= t <= b + 0.3 for a, b in windows):
            m = remove(Image.fromarray(fr), session=sess, only_mask=True)
            masks[i] = np.asarray(m.convert("L"))
            done += 1
            if done % 20 == 0:
                print(f"  máscaras: {done}", flush=True)
    np.savez_compressed(cpath, m=masks)
    return masks


def mask_at(masks, t, mfps):
    if masks is None:
        return None
    x = t * mfps
    i = int(x)
    i = min(i, len(masks) - 1)
    j = min(i + 1, len(masks) - 1)
    f = x - int(x)
    m = masks[i].astype(np.float32) * (1 - f) + masks[j].astype(np.float32) * f
    m = np.clip((m - 70) * 255 / 150, 0, 255).astype(np.uint8)          # bordas mais firmes
    return Image.fromarray(m).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.6))


# =================================================================== render
class Render:
    def __init__(self, cfg, base, args):
        self.cfg, self.ctx = cfg, Ctx(cfg, base)
        self.src = self.ctx.path(cfg["video"])
        if not os.path.exists(self.src):
            die(f"vídeo não encontrado: {self.src}")
        self.start = float(cfg.get("inicio", 0))
        full = duration(self.src)
        self.dur = min(float(cfg.get("fim", full)), full) - self.start
        self.fx = sorted([e for e in cfg.get("efeitos", [])], key=lambda e: LAYER.get(e["tipo"], 3))
        for e in self.fx:
            if e["tipo"] not in FX:
                die(f"efeito desconhecido: {e['tipo']} (opções: {', '.join(sorted(FX))})")
        self.mfps = float(cfg.get("mascara_fps", args.mask_fps))
        wins = [tuple(e["t"]) for e in self.fx if e["tipo"] in NEEDS_MASK or (e["tipo"] == "zoom" and "cy" not in e)]
        self.masks = None
        if wins:
            print(f"Recortando a pessoa ({len(wins)} trechos, {cfg.get('mascara_modelo', args.mask_model)})...", flush=True)
            self.masks = compute_masks(self.src, self.start, self.dur, wins, self.mfps,
                                       cfg.get("mascara_modelo", args.mask_model))
        self.words = build_words(cfg, self.ctx, self.start)

    def compose(self, arr, t):
        cv = Image.fromarray(arr).convert("RGBA")
        mk = None
        active = [e for e in self.fx if e["t"][0] <= t < e["t"][1]]
        if any(e["tipo"] in NEEDS_MASK or e["tipo"] == "zoom" for e in active):
            mk = mask_at(self.masks, t, self.mfps)
        for e in active:
            self.ctx.frame = cv.convert("RGB")
            et, rem = t - e["t"][0], e["t"][1] - t
            if e["tipo"] in NEEDS_MASK and mk is None:
                continue
            cv = FX[e["tipo"]](self.ctx, cv, mk, e, et, rem)
            if cv.size != (W, H):
                cv = cv.resize((W, H))
        if self.words:
            draw_captions(self.ctx, cv, self.words, t, self.cfg["legendas"])
        return cv.convert("RGB")

    def frame_at(self, t):
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(self.start + t), "-i", self.src, "-vf", vf,
                              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        arr = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.compose(arr, t)

    def run(self, out):
        require("ffmpeg")
        os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
        enc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-ss", str(self.start), "-t", str(self.dur), "-i", self.src,
             "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out],
            stdin=subprocess.PIPE)
        n = 0
        for i, arr in enumerate(reader(self.src, self.start, self.dur, W, H, FPS)):
            enc.stdin.write(self.compose(arr, i / FPS).tobytes())
            n += 1
            if n % 90 == 0:
                print(f"  {n / FPS:.0f}s / {self.dur:.0f}s", flush=True)
        enc.stdin.close()
        enc.wait()
        print(f"OK -> {out} ({n / FPS:.1f}s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--preview-frame", nargs=2, metavar=("SEG", "PNG"))
    ap.add_argument("--contact-sheet", metavar="PNG", help="um quadro no meio de cada efeito, lado a lado")
    ap.add_argument("--mask-model", default="u2net_human_seg", help="u2net_human_seg (melhor) ou u2netp (rápido)")
    ap.add_argument("--mask-fps", type=float, default=10, help="máscaras por segundo (interpoladas)")
    a = ap.parse_args()
    with open(a.config, encoding="utf-8") as fh:
        cfg = json.load(fh)
    r = Render(cfg, os.path.dirname(os.path.abspath(a.config)), a)
    if a.preview_frame:
        r.frame_at(float(a.preview_frame[0])).save(a.preview_frame[1])
        print("OK ->", a.preview_frame[1])
    elif a.contact_sheet:
        ts = [(e["t"][0] + e["t"][1]) / 2 for e in cfg.get("efeitos", [])] or [r.dur / 2]
        thumbs = [r.frame_at(t).resize((270, 480)) for t in ts]
        cols = min(6, len(thumbs))
        rows = math.ceil(len(thumbs) / cols)
        sheet = Image.new("RGB", (cols * 280 + 10, rows * 490 + 10), (30, 30, 30))
        for i, th in enumerate(thumbs):
            sheet.paste(th, (10 + (i % cols) * 280, 10 + (i // cols) * 490))
        sheet.save(a.contact_sheet)
        print("OK ->", a.contact_sheet)
    else:
        r.run(a.output)


if __name__ == "__main__":
    main()
