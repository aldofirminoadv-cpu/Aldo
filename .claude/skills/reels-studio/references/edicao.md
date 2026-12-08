# Edição de vídeos enviados

## Inspecionar
```
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of compact bruto.mp4
ffmpeg -i bruto.mp4 -vf "fps=1/2,scale=270:-1,tile=4x4" -frames:v 1 contato.png   # folha de contato
```

## Legendas (.srt)
1. Transcreva com `picsart_media_transcribe` (rode `picsart_media_probe` antes) ou peça o texto ao usuário.
2. Quebre em blocos de 2–5 palavras, 0,6–1,8 s cada, sincronizados com a fala; corrija ortografia e nomes.
3. Formato:
```
1
00:00:00,000 --> 00:00:01,200
Ninguém te conta isso

2
00:00:01,200 --> 00:00:02,600
sobre crescer no Instagram
```
Se usar `--start`/`--speed`, os tempos do .srt devem ser os do vídeo **já cortado/acelerado**.

## Script principal
`scripts/edit_video.py` — opções:
| Opção | Uso |
|---|---|
| `--start/--end` | corte em segundos |
| `--speed 1.05–1.15` | ritmo mais dinâmico sem ficar artificial |
| `--reframe blur/crop/none` | horizontal → vertical |
| `--hook "texto"` / `--hook-duration` | gancho grande no topo |
| `--srt` / `--caption-size` / `--caption-color` | legendas queimadas (cor ASS `&H00BBGGRR`, ex. amarelo `&H0015CCFA`) |
| `--cta` / `--cta-duration` | chamada final em destaque |
| `--handle` | @ discreto |
| `--music` / `--music-volume` / `--mute-original` | trilha (use só músicas com direito de uso; para áudio em alta do Instagram prefira `audioConfiguration` no Metricool) |

## Juntar vários clipes
Edite cada clipe com as mesmas opções de saída e depois:
```
printf "file '%s'\n" clipe1.mp4 clipe2.mp4 clipe3.mp4 > lista.txt
ffmpeg -f concat -safe 0 -i lista.txt -c copy junto.mp4
```
Aplique `--hook`/`--cta` só no arquivo final (rode `edit_video.py junto.mp4 ... --reframe none`).

## Ritual de edição por pedidos (antes de renderizar)
Método do @ninja.automacoes (23/11/2026) — reduz retrabalho e deixa a revisão do Aldo objetiva ("troca o 2, mantém o resto"):
1. **3 pastas por vídeo** — `bruto/` (vídeo bruto), `referencia/` (Reels de referência) e `pronto/` (Reel final).
2. **Storyboard numerado antes de renderizar** — lista numerada do que entra no vídeo, aprovada antes de exportar.
3. **Correção pelo número** — ajustes pedidos pelo número da cena ("corrige o 3"), nunca reescrevendo o vídeo inteiro.

## Sonorização pontual
Som é o ponto fraco da edição por IA. Além da trilha de fundo original gerada por código (`scripts/trilha.py`), coloque **efeito sonoro pontual** (whoosh, batida, selo) no momento certo da linha do tempo:
- **Openverse API** — mais de 5,2 milhões de áudios livres; o agente busca e baixa sozinho.
- **Real SFX** — analisa a linha do tempo, detecta os momentos que pedem som e coloca o efeito no quadro exato.
- **Earshot 0.3** — código aberto; cria um efeito sonoro novo a partir de um pedido em texto, quando a biblioteca não tem o que precisa.

## Capa
```
ffmpeg -ss 0.8 -i reel.mp4 -frames:v 1 capa.jpg
```

## Especificações de entrega
1080×1920, 30 fps, H.264 High, yuv420p, AAC 48 kHz, -14 LUFS, `+faststart`, 3–90 s (Reels), ≤ 60 s para Shorts.
