#!/usr/bin/env python3
"""Edita um vídeo enviado pelo usuário e entrega um Reel 9:16 pronto para postar.

Faz, em uma única passada de ffmpeg:
  - corte (--start/--end) e aceleração (--speed)
  - reenquadramento 1080x1920 (blur de fundo ou crop central)
  - gancho em texto grande nos primeiros segundos (--hook)
  - legendas queimadas a partir de um .srt (--srt)
  - chamada para ação no final (--cta) e @ do perfil (--handle)
  - trilha sonora mixada (--music) e volume normalizado para -14 LUFS

Exemplo:
  python3 edit_video.py entrada.mp4 -o reel.mp4 --start 2 --end 32 \
      --hook "3 erros que travam seu crescimento" --srt legendas.srt \
      --cta "Salva pra não esquecer" --handle @meuperfil \
      --music trilha.mp3 --music-volume 0.15
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import die, find_font, probe, require, wrap_words  # noqa: E402

W, H = 1080, 1920


def esc_path(p):
    """Escapa um caminho para uso dentro de um filtro ffmpeg."""
    return p.replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


def write_text(tmp, name, text, max_chars):
    lines = []
    for para in text.split("\\n"):
        lines += wrap_words(para.split(), max_chars)
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path, len(lines)


def drawtext(textfile, font, size, y, enable, color="white", box=True, boxcolor="black@0.55", border=True):
    parts = [
        f"fontfile='{esc_path(font)}'",
        f"textfile='{esc_path(textfile)}'",
        f"fontsize={size}",
        f"fontcolor={color}",
        "line_spacing=12",
        "text_align=C",
        "x=(w-text_w)/2",
        f"y={y}",
        f"enable='{enable}'",
    ]
    if border:
        parts += ["borderw=4", "bordercolor=black@0.85"]
    if box:
        parts += ["box=1", f"boxcolor={boxcolor}", "boxborderw=28"]
    return "drawtext=" + ":".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float)
    ap.add_argument("--speed", type=float, default=1.0, help="1.1 = 10%% mais rápido (bom para ritmo)")
    ap.add_argument("--reframe", choices=["blur", "crop", "none"], default="blur")
    ap.add_argument("--hook", help="Texto do gancho (use \\n para quebrar linha)")
    ap.add_argument("--hook-duration", type=float, default=3.0)
    ap.add_argument("--srt", help="Arquivo .srt com as legendas")
    ap.add_argument("--caption-size", type=int, default=15, help="Tamanho da legenda (escala ASS)")
    ap.add_argument("--caption-color", default="&H00FFFFFF", help="Cor ASS (&HBBGGRR)")
    ap.add_argument("--cta", help="Chamada para ação mostrada nos últimos segundos")
    ap.add_argument("--cta-duration", type=float, default=3.0)
    ap.add_argument("--handle", help="@ do perfil exibido discretamente")
    ap.add_argument("--music", help="Arquivo de trilha (mp3/wav/m4a)")
    ap.add_argument("--music-volume", type=float, default=0.18)
    ap.add_argument("--mute-original", action="store_true")
    ap.add_argument("--font", help="Nome ou caminho da fonte")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=20)
    args = ap.parse_args()

    require("ffmpeg")
    if not os.path.exists(args.input):
        die(f"arquivo não encontrado: {args.input}")
    info = probe(args.input)
    font = find_font(args.font)

    end = args.end if args.end else info["duration"]
    if end <= args.start:
        die("--end precisa ser maior que --start")
    out_dur = (end - args.start) / args.speed

    tmp = tempfile.mkdtemp(prefix="reels_")
    try:
        vf = []
        # 1) velocidade + fps
        vf.append(f"[0:v]setpts=PTS/{args.speed},fps={args.fps},setsar=1[v0]")
        last = "v0"
        # 2) reenquadramento
        if args.reframe == "blur":
            vf.append(f"[{last}]split[bgsrc][fgsrc]")
            vf.append(f"[bgsrc]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=40,eq=brightness=-0.08[bg]")
            vf.append(f"[fgsrc]scale={W}:{H}:force_original_aspect_ratio=decrease[fg]")
            vf.append("[bg][fg]overlay=(W-w)/2:(H-h)/2[v1]")
            last = "v1"
        elif args.reframe == "crop":
            vf.append(f"[{last}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[v1]")
            last = "v1"
        else:
            vf.append(f"[{last}]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2[v1]")
            last = "v1"

        overlays = []
        # 3) legendas
        if args.srt:
            if not os.path.exists(args.srt):
                die(f"srt não encontrado: {args.srt}")
            srt_copy = os.path.join(tmp, "caps.srt")
            shutil.copy(args.srt, srt_copy)
            fonts_dir = os.path.dirname(font)
            family = subprocess.run(["fc-query", "-f", "%{family[0]}", font], capture_output=True, text=True).stdout \
                if shutil.which("fc-query") else "DejaVu Sans"
            style = (f"Fontname={family or 'DejaVu Sans'},Fontsize={args.caption_size},Bold=1,"
                     f"PrimaryColour={args.caption_color},OutlineColour=&H00000000,BorderStyle=1,"
                     "Outline=3,Shadow=0,Alignment=2,MarginV=70")
            overlays.append(f"subtitles='{esc_path(srt_copy)}':fontsdir='{esc_path(fonts_dir)}'"
                            f":original_size={W}x{H}:force_style='{style}'")
        # 4) gancho
        if args.hook:
            tf, n = write_text(tmp, "hook.txt", args.hook, 16)
            overlays.append(drawtext(tf, font, 84, "h*0.20", f"lt(t,{args.hook_duration})",
                                     boxcolor="black@0.6"))
        # 5) CTA
        if args.cta:
            tf, n = write_text(tmp, "cta.txt", args.cta, 18)
            overlays.append(drawtext(tf, font, 72, "h*0.62", f"gte(t,{max(0, out_dur - args.cta_duration)})",
                                     color="black", boxcolor="0xFACC15@0.95", border=False))
        # 6) @handle
        if args.handle:
            path = os.path.join(tmp, "handle.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(args.handle)
            overlays.append(drawtext(path, font, 40, "h*0.07", "1", color="white@0.85", box=False))
        if overlays:
            vf.append(f"[{last}]" + ",".join(overlays) + "[vout]")
        else:
            vf.append(f"[{last}]null[vout]")

        # áudio
        inputs = ["-ss", str(args.start), "-to", str(end), "-i", args.input]
        af = []
        audio_out = None
        use_orig = info["has_audio"] and not args.mute_original
        if use_orig:
            tempo = []
            s = args.speed
            while s > 2.0:
                tempo.append("atempo=2.0"); s /= 2.0
            while s < 0.5:
                tempo.append("atempo=0.5"); s /= 0.5
            tempo.append(f"atempo={s}")
            af.append(f"[0:a]{','.join(tempo)}[a0]")
        if args.music:
            if not os.path.exists(args.music):
                die(f"música não encontrada: {args.music}")
            inputs += ["-stream_loop", "-1", "-i", args.music]
            fade_st = max(0, out_dur - 1.5)
            af.append(f"[1:a]volume={args.music_volume if use_orig else 1.0},"
                      f"atrim=0:{out_dur},afade=t=in:d=0.5,afade=t=out:st={fade_st}:d=1.5[m]")
            if use_orig:
                af.append("[a0][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[amix]")
                src = "amix"
            else:
                src = "m"
        elif use_orig:
            src = "a0"
        else:
            src = None
        if src:
            af.append(f"[{src}]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
            audio_out = "aout"

        graph = ";".join(vf + af)
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", *inputs,
               "-filter_complex", graph, "-map", "[vout]"]
        if audio_out:
            cmd += ["-map", f"[{audio_out}]", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-t", f"{out_dur:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
                "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", args.output]
        print("ffmpeg:", " ".join(cmd[:6]), "...", file=sys.stderr)
        r = subprocess.run(cmd)
        if r.returncode != 0:
            die("ffmpeg falhou (veja a mensagem acima)")
        print(f"OK -> {args.output} ({out_dur:.1f}s, {W}x{H})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
