#!/usr/bin/env python3
"""Guarda fotos do usuário na pasta da marca e gera o recorte sem fundo (PNG) para usar como
figurinha/recorte nos vídeos (sticker com "src", image style "cutout", collage).

  pip install "rembg[cpu]"      # uma vez; o 1º uso baixa o modelo (~1 GB para birefnet-portrait)
  python3 cutout.py foto1.jpg foto2.jpg --nome camiseta-azul_sorrindo
  python3 cutout.py fotos/*.jpg --model u2net_human_seg      # modelo leve (~170 MB, menos memória)

Saída: marca/fotos/originais/aldo_<nome>.jpg (já girada certo, até 2000 px) e
       marca/fotos/recortes/aldo_<nome>.png. Depois, use "marca:fotos/recortes/aldo_<nome>.png" no roteiro
       e adicione a foto ao catálogo em marca/README.md.
Cada foto roda num processo separado para não estourar a memória.
"""
import argparse
import os
import subprocess
import sys

MARCA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "marca", "fotos")


def one(src, dst_orig, dst_cut, model, max_side):
    from PIL import Image, ImageOps
    from rembg import new_session, remove
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.thumbnail((2000, 2000), Image.LANCZOS)
    im.save(dst_orig, quality=90)
    small = im.copy()
    small.thumbnail((max_side, max_side), Image.LANCZOS)
    out = remove(small, session=new_session(model), post_process_mask=True)
    bb = out.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    if bb:
        out = out.crop(bb)
    out.save(dst_cut, optimize=True)
    print(f"OK -> {dst_cut} {out.size}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fotos", nargs="+")
    ap.add_argument("--nome", help="nome descritivo (roupa_pose); com várias fotos vira nome_1, nome_2...")
    ap.add_argument("--model", default="birefnet-portrait")
    ap.add_argument("--max", type=int, default=1400, help="lado máximo do recorte")
    ap.add_argument("--_one", nargs=3, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args._one:
        one(args.fotos[0], args._one[0], args._one[1], args.model, int(args._one[2]))
        return
    os.makedirs(os.path.join(MARCA, "originais"), exist_ok=True)
    os.makedirs(os.path.join(MARCA, "recortes"), exist_ok=True)
    for k, f in enumerate(args.fotos, 1):
        base = args.nome or os.path.splitext(os.path.basename(f))[0]
        if args.nome and len(args.fotos) > 1:
            base = f"{args.nome}_{k}"
        base = base if base.startswith("aldo_") else f"aldo_{base}"
        o = os.path.join(MARCA, "originais", base + ".jpg")
        c = os.path.join(MARCA, "recortes", base + ".png")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), f, "--model", args.model, "--_one", o, c, str(args.max)])
        if r.returncode != 0:
            print(f"falhou: {f} (tente --model u2net_human_seg)", file=sys.stderr)


if __name__ == "__main__":
    main()
