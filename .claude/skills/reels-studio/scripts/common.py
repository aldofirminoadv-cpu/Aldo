"""Utilitários compartilhados pelos scripts do Reels Studio."""
import json
import shutil
import subprocess
import sys

FONT_CANDIDATES = [
    "Inter:style=Black",
    "Inter:style=ExtraBold",
    "Inter:style=Bold",
    "Montserrat:style=Black",
    "Poppins:style=Bold",
    "DejaVu Sans:style=Bold",
    "Liberation Sans:style=Bold",
]


def die(msg):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(1)


def require(binary):
    if not shutil.which(binary):
        die(f"'{binary}' não encontrado. Instale (ex.: apt-get install -y ffmpeg).")


def find_font(preferred=None):
    """Retorna o caminho de um arquivo de fonte em negrito disponível."""
    if preferred and ("/" in preferred or preferred.endswith((".ttf", ".otf"))):
        return preferred
    candidates = ([preferred] if preferred else []) + FONT_CANDIDATES
    if shutil.which("fc-match"):
        for name in candidates:
            try:
                out = subprocess.run(
                    ["fc-match", "-f", "%{file}|%{family}", name],
                    capture_output=True, text=True, check=True,
                ).stdout
            except subprocess.CalledProcessError:
                continue
            path, _, family = out.partition("|")
            wanted = name.split(":")[0].lower()
            if path and wanted in family.lower():
                return path
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/Library/Fonts/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"):
        try:
            open(p).close()
            return p
        except OSError:
            pass
    die("Nenhuma fonte encontrada; passe --font /caminho/fonte.ttf")


def probe(path):
    require("ffprobe")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        die(f"ffprobe falhou em {path}: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    w, h = (int(v["width"]), int(v["height"])) if v else (0, 0)
    if v:  # considera rotação de vídeos de celular
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            rot = int(sd.get("rotation", rot) or 0)
        rot = int(v.get("tags", {}).get("rotate", rot) or rot)
        if abs(rot) in (90, 270):
            w, h = h, w
    return {
        "duration": float(data["format"].get("duration", 0) or 0),
        "width": w,
        "height": h,
        "has_audio": a is not None,
    }


def hex_to_rgb(value):
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def wrap_words(words, max_chars):
    lines, cur = [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if len(test) > max_chars and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines
