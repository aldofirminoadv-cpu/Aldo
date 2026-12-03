#!/usr/bin/env python3
"""Ranqueia Reels raspados (Apify instagram-reel-scraper / hashtag / search) e
mostra o que está em alta: melhores vídeos, ganchos, hashtags, áudios e duração ideal.

Uso:
  python3 rank_trends.py dados.json [mais.json ...] [--followers seguidores.json] [--top 15] [--md saida.md]

- dados.json: lista de itens do dataset (get-dataset-items) — salve a resposta em arquivo.
- seguidores.json (opcional): {"perfil": 123000, ...} para calcular views/seguidor (viralidade real).
"""
import argparse
import collections
import datetime as dt
import json
import re
import statistics
import sys


def g(item, *keys, default=0):
    for k in keys:
        v = item.get(k)
        if v not in (None, "", -1):
            return v
    return default


def parse_ts(v):
    if not v:
        return None
    try:
        return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


def hook_of(caption):
    first = (caption or "").strip().split("\n")[0]
    first = re.sub(r"#\w+", "", first).strip()
    return first[:110]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--followers")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--md")
    args = ap.parse_args()

    items = []
    for f in args.files:
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            data = data.get("items") or data.get("data") or [data]
        items += data
    followers = {}
    if args.followers:
        with open(args.followers, encoding="utf-8") as fh:
            followers = {k.lower(): v for k, v in json.load(fh).items()}

    now = dt.datetime.now(dt.timezone.utc)
    rows, seen = [], set()
    for it in items:
        url = it.get("url") or it.get("shortCode")
        if url in seen:
            continue
        seen.add(url)
        views = g(it, "videoPlayCount", "videoViewCount", "playCount", "viewsCount")
        likes = g(it, "likesCount")
        comments = g(it, "commentsCount")
        shares = g(it, "sharesCount")
        owner = (it.get("ownerUsername") or "").lower()
        ts = parse_ts(it.get("timestamp"))
        hours = max((now - ts).total_seconds() / 3600, 1) if ts else 24 * 7
        eng = likes + 2 * comments + 3 * shares
        eng_rate = eng / views if views else 0
        velocity = views / hours
        fol = followers.get(owner)
        reach_ratio = views / fol if fol else None
        # pontuação: velocidade de views (log) + engajamento + alcance além da base
        score = (velocity ** 0.5) * (1 + 8 * eng_rate) * (1 + min(reach_ratio or 0, 20) / 5)
        music = it.get("musicInfo") or {}
        audio = None
        if isinstance(music, dict) and music.get("song_name"):
            audio = f"{music.get('song_name')} — {music.get('artist_name', '')}".strip(" —")
            if music.get("uses_original_audio"):
                audio = f"(áudio original) {owner}"
        rows.append({
            "url": it.get("url") or f"https://www.instagram.com/reel/{it.get('shortCode')}/",
            "owner": owner, "views": views, "likes": likes, "comments": comments, "shares": shares,
            "eng_rate": eng_rate, "velocity": velocity, "reach_ratio": reach_ratio, "score": score,
            "duration": g(it, "videoDuration", default=None), "hook": hook_of(it.get("caption")),
            "hashtags": [h.lower() for h in (it.get("hashtags") or [])], "audio": audio,
            "transcript": (it.get("transcript") or "")[:200],
        })

    if not rows:
        print("Nenhum item encontrado.", file=sys.stderr)
        sys.exit(1)
    rows.sort(key=lambda r: r["score"], reverse=True)
    top = rows[: args.top]

    out = [f"# Tendências — {len(rows)} reels analisados ({now:%d/%m/%Y})", "",
           "## Top Reels (por velocidade de views × engajamento × alcance)", "",
           "| # | Perfil | Views | Views/h | Engaj. | Views/seguidor | Duração | Gancho |",
           "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(top, 1):
        rr = f"{r['reach_ratio']:.1f}x" if r["reach_ratio"] else "-"
        dur = f"{r['duration']:.0f}s" if r["duration"] else "-"
        hook = r["hook"].replace("|", "/") or "(sem legenda)"
        out.append(f"| {i} | [{r['owner']}]({r['url']}) | {r['views']:,} | {r['velocity']:,.0f} | "
                   f"{r['eng_rate']*100:.1f}% | {rr} | {dur} | {hook} |")

    top_half = rows[: max(5, len(rows) // 3)]
    tags = collections.Counter(t for r in top_half for t in r["hashtags"])
    audios = collections.Counter(r["audio"] for r in top_half if r["audio"])
    durs = [r["duration"] for r in top_half if r["duration"]]
    out += ["", "## Hashtags que mais aparecem nos vídeos de melhor desempenho", "",
            ", ".join(f"#{t} ({c})" for t, c in tags.most_common(20)) or "-",
            "", "## Áudios em alta entre os melhores", ""]
    out += [f"- {a} ({c}x)" for a, c in audios.most_common(10)] or ["-"]
    if durs:
        out += ["", "## Duração", "",
                f"Mediana dos melhores: **{statistics.median(durs):.0f}s** "
                f"(faixa {min(durs):.0f}–{max(durs):.0f}s)"]
    eng_all = [r["eng_rate"] for r in rows if r["views"]]
    if eng_all:
        out += ["", f"Engajamento mediano do nicho: **{statistics.median(eng_all)*100:.1f}%** "
                    "(likes + 2×comentários + 3×compartilhamentos ÷ views)"]
    text = "\n".join(out)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
