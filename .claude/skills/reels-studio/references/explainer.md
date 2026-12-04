# Estilo "explicativo em camadas" (`scripts/explainer.py`)

Referência analisada: @renatomorais.ai (reels de notícia/curiosidade feitos com IA, 14–67 s, sem rosto).
O que faz esse formato reter: **uma informação nova a cada 1–3 s**, sempre com um elemento gráfico entrando
(foto, print, carimbo, seta, número), legenda grande palavra a palavra e efeito sonoro em cada entrada.

## Anatomia do formato (o que copiar como *técnica*, nunca o conteúdo)
| Momento | O que aparece | Elemento no roteiro |
|---|---|---|
| 0–3 s gancho | pergunta/dado chocante em caixa alta + marca-texto + carimbo ("VERDADE", "NÃO FAZ", "DESMENTIDO") | `title` + `stamp` |
| ~4–8 s | primeira prova: foto/print em cartão com etiqueta de fonte; mira em cima do detalhe | `image` (card/cutout) + `pill` + `reticle` |
| 7–10 s micro-CTA | caixa de comentário digitando a palavra-chave | `comment` |
| meio | fluxograma, linha do tempo, checklist, gráfico, placar, tela dividida boato × fato, citação | `flow`, `timeline`, `checklist`, `chart`, `scoreboard`, `split`, `quote` |
| fim | CTA "segue / comenta / salva" + @ em pílula | `pill`, `chat`, `comment` |

Visual: fundo escuro (ou foto desfocada com vinheta e zoom lento), uma cor de destaque forte (no perfil do
Aldo: amarelo #FACC15 sobre azul #0A1A3F), texto branco com contorno, cantos arredondados, sombra suave.
Transições: corte seco na maioria; `whip` (zoom rápido com borrão), `flash`, `glitch`, `slide` nas viradas de assunto.

## Como usar
```
python3 scripts/explainer.py roteiro.json -o x --contact-sheet folha.png   # confira antes
python3 scripts/explainer.py roteiro.json -o reel.mp4                      # ~2x o tempo do vídeo
```
Exemplo completo: `examples/explainer/01_caminho_da_demanda.json` (30 s, todos os blocos principais).

## Estrutura do JSON
```json
{
  "handle": "@aldobolinha",
  "theme": {"bg": "#0A1A3F", "panel": "#12244F", "accent": "#FACC15", "alert": "#E23B2A", "muted": "#7C8DB5", "ink": "#0A1A3F"},
  "captions": {"chunk": 4, "y": 0.79, "size": 62},      // ou {"srt": "legendas.srt"} ou false
  "narration": "voz.mp3", "music": "trilha.mp3",         // opcionais; a música abaixa sozinha quando a voz entra
  "progress_bar": true, "sfx": true,
  "scenes": [
    {"duration": 3.4, "transition": "whip", "bg": {"grid": true},
     "say": "Texto falado/legendado desta cena",
     "elements": [ {"type": "title", "text": "...", "highlight": ["palavra"], "y": 0.3, "at": 0} ]}
  ]
}
```
- `say` vira legenda palavra a palavra (a palavra falada fica na cor de destaque). Com narração gravada, prefira `captions.srt`.
- `bg`: `{"color"}`, `{"grid": true}`, `{"image", "blur", "dim", "pan", "kenburns"}` ou `{"video", "dim"}`.
- `transition`: `cut` (padrão), `whip`, `flash`, `glitch`, `slide`, `fade`.
- Todo elemento aceita: `at` (s dentro da cena), `until`, `x`/`y` (0–1, centro), `enter`
  (`pop`, `zoom`, `stamp`, `slide_up`, `slide_down`, `slide_left`, `slide_right`, `fade`, `none`), `enter_time`.
- Cores aceitam nome do tema (`accent`, `alert`, `muted`, `panel`, `text`) ou hex.
- Emoji é removido do vídeo (a fonte não tem) — use emoji só na legenda do post.

## Catálogo de elementos
| `type` | Campos | Uso |
|---|---|---|
| `title` | `text`, `size`, `highlight[]`, `marker`, `w` | manchete com marca-texto animado |
| `text` | `text`, `size`, `color` | frase de apoio |
| `pill` | `text`, `color`, `size`, `dot` | "FONTE: Câmara • 12/11", "@perfil", "VOCÊ SABIA?" |
| `stamp` | `text`, `color`, `angle`, `size` | carimbo com tremida + som de pancada |
| `image` | `src`, `style` (`card`, `full`, `circle`, `polaroid`, `cutout`), `w`, `h`, `label`, `radius` | montagem de fotos/prints; `cutout` = PNG sem fundo vira adesivo com borda branca |
| `counter` | `from`, `to`, `prefix`, `suffix`, `dur`, `label` | odômetro com som de roleta |
| `flow` | `nodes[]`, `edges`, `direction` (`vertical`, `horizontal`, `zigzag`), `positions`, `step`, `numbers` | fluxograma: nós entram em sequência, setas se desenham, pontos correm pelas setas |
| `timeline` | `items[{label,text}]`, `step`, `alert_last` | linha do tempo vertical numerada |
| `checklist` | `items[]`, `step` | itens com ✓ desenhado |
| `chart` | `kind` `bar` (`bars[{label,value,prefix,suffix,color}]`) ou `line` (`points[]`, `labels[]`) | gráfico que cresce |
| `scoreboard` | `left`, `right`, `steps[[t,a,b]]` | placar "VERDADE 2 × 0 BOATO" que pulsa a cada ponto |
| `split` | `a`/`b` `{label,text,highlight,image,bg,color}` | tela dividida boato × fato, antes × depois |
| `quote` | `text`, `name`, `role`, `photo`, `highlight[]` | card de citação (só falas reais, com fonte) |
| `comment` | `keyword`, `avatar`, `placeholder` | caixa de comentário digitando a palavra-chave (CTA) |
| `chat` | `messages[{from: left/right, text}]`, `step`, `whatsapp` | conversa com "digitando…" |
| `reticle` | `box [x,y,w,h]`, `label` | mira de destaque sobre parte da imagem |
| `arrow` | `from [x,y]`, `to [x,y]` | seta apontando algo |

Sons automáticos: `pop` em cada entrada, `stamp` no carimbo, `tick` no contador, `type` na digitação,
`whoosh`/`glitch` nas transições. Desligue com `"sfx": false`.

## Receitas rápidas
- **Verdade × boato (mandato):** `scoreboard` no topo → por rodada: `title` com a frase + `image` (print oficial) + `stamp` VERDADE/BOATO → `pill` com a fonte.
- **Como funciona (educação cívica):** `title` → `flow` de 3–5 passos → `checklist` → `comment` CTA.
- **Prestação de contas:** `counter` (número real) → `chart` bar comparando → `timeline` das etapas → `pill` fonte.
- **Montagem de fotos do bairro/evento:** fundo `image` desfocado + 3 `image` card em cascata com `label` do lugar.

## Regras para o nicho político
Fonte em toda afirmação com número (`pill` "FONTE: …"); prints só de documentos públicos; nunca colocar fala
inventada em `quote`/`chat` atribuída a pessoa real (o `chat` do exemplo é ilustrativo — deixe isso claro ou use
mensagens reais com autorização e sem dados pessoais). Ver `nicho_politico.md`.
