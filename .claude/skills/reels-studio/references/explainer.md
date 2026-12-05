# Estilo "explicativo em camadas" (`scripts/explainer.py` + `scripts/narrate.py`)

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
Exemplos: `examples/explainer/01_caminho_da_demanda.json` (fluxograma, checklist, chat, boato × fato) e
`examples/explainer/02_praia_limpa_mix.json` (a mistura completa: colagem, figurinhas, vídeo no celular, B-roll de fundo,
rabiscos, contador, pinos de mapa, card de publicação, câmera, granulação e 6 transições diferentes).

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

## Direção de montagem — a "mistura" que prende a atenção
O segredo do formato não é um efeito, é **trocar de recurso visual a cada frase da narração**. Para cada
frase do roteiro, escolha o recurso pelo *tipo de informação* e nunca repita o mesmo tipo duas cenas seguidas:

| A frase fala de… | Recurso principal | Tempero (escolha 1–2) |
|---|---|---|
| gancho / pergunta | `title` grande + `collage` ou `video` de fundo | `sticker` palavra ("ALERTA", "URGENTE"), `punch` |
| um número | `counter` ou `ring` | `scribble` underline, `pill` com a fonte, `sticker` emoji |
| um lugar | `bg.image` do lugar + `pins` | `pill` com o bairro, `camera` aproximando |
| uma data / prazo | `calendar` | `scribble` circle no dia, `timeline` |
| um processo / "como funciona" | `flow` ou `checklist` | `icons` |
| antes × depois, boato × fato | `split` | `stamp` VERDADE/BOATO, `scoreboard` |
| documento, notícia, publicação | `post` (style `news` ou `post`), `image` print | `reticle` ou `scribble` box no trecho, `quote` |
| um vídeo/registro real | `video` em cartão ou `phone` | `sticker` "ASSISTA" + `scribble` arrow |
| pessoas / comunidade | `collage` de fotos, `image` style `cutout` | `sticker` emoji (💙 🙌), `chat` |
| pedido de ação | `comment` digitando a palavra-chave | `sticker` 👇, `pill` com o @, `punch` |

Camadas por cena (de trás para frente): **fundo que se mexe** (vídeo, foto com zoom, `neon`, `paper`, `grid`) →
**mídia principal** → **gráfico/texto** → **tempero** (figurinha, rabisco, carimbo) → **legenda palavra a palavra**.
Cada camada entra com uma pequena defasagem (`at` 0, 0.3, 0.8, 1.4 s) — é isso que dá a sensação de edição "cheia".
Transições alternadas: `whip` → `swipe_up` → `iris` → `cut` → `zoom_in` → `flash`. Um `punch` de zoom em toda
palavra forte da narração.

### De onde vem cada mídia
- **Fotos e vídeos do usuário** (sessões, visitas, bairros): melhor opção — reais e de graça.
- **Recorte de pessoa/objeto para figurinha**: Adobe `image_remove_background` (ou Picsart) → PNG → `image` style `cutout` ou `sticker` com `src`.
- **Prints de documentos públicos** (Diário Oficial, site da Câmara/Prefeitura): `image` ou `post` style `news` com a fonte.
- **B-roll gerado por IA** (paisagem, objeto, ilustração — nunca pessoa real): Adobe Firefly, Picsart ou Figma Weave; pago — avise antes e marque o post como IA.
- **Emojis como figurinhas**: grátis, já vêm na fonte colorida do sistema.
- **Vídeos de terceiros**: não. Só a ideia/técnica.

## Narração por IA (`scripts/narrate.py`)
```
pip install edge-tts                         # uma vez, no computador que vai gerar
python3 scripts/narrate.py roteiro.json -o roteiro_narrado.json --voice pt-BR-AntonioNeural --rate +8%
python3 scripts/explainer.py roteiro_narrado.json -o reel.mp4
```
- Gera a voz de cada `say`, **ajusta a duração das cenas à fala** e grava o tempo exato de cada palavra
  (legenda sincronizada, sem atravessar troca de cena). A música (`music`) abaixa sozinha quando a voz entra.
- Vozes pt-BR: `pt-BR-AntonioNeural`, `pt-BR-FranciscaNeural`, `pt-BR-ThalitaMultilingualNeural`.
- Gravação própria do vereador: `--audio voz.mp3` (cenas proporcionais ao texto; para legenda exata, transcreva
  com `picsart_media_transcribe` e use `captions.srt`).
- Voz local (sem depender do serviço da Microsoft): `--engine kokoro --voice pm_alex` (masc., padrão),
  `pm_santa` (masc.) ou `pf_dora` (fem.). `pip install kokoro-onnx soundfile`; baixa ~350 MB do GitHub na
  1ª vez (`~/.cache/reels-studio/kokoro`). Tempo das frases exato, palavras distribuídas dentro da frase.
- Locutor (voz sintética) fala em **3ª pessoa** ("o mandato do vereador Aldo Bolinha"), nunca "eu/meu":
  em 1ª pessoa pareceria a voz do vereador. `min_duration` = duração original da cena evita encurtar a montagem.
- Sem internet: `--engine test` gera silêncio com tempos estimados, só para conferir o ritmo.
- Trilha de fundo original (sem direitos de terceiros): `python3 scripts/trilha.py -o trilha.m4a --dur 41
  --clima animado|calmo|tenso`, depois `"music": "trilha.m4a", "music_volume": 0.15` no roteiro narrado.
- Voz sintética nunca imita pessoa real; post com voz de IA vai marcado como IA (`isAiGenerated`).
- Como as durações mudam, mantenha os `at` dos elementos dentro de ~70% da duração da fala.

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
| `checklist` | `items[]`, `step`, `size` (padrão 50; encolhe sozinho para caber) | itens com ✓ desenhado |
| `chart` | `kind` `bar` (`bars[{label,value,prefix,suffix,color}]`) ou `line` (`points[]`, `labels[]`) | gráfico que cresce |
| `scoreboard` | `left`, `right`, `steps[[t,a,b]]` | placar "VERDADE 2 × 0 BOATO" que pulsa a cada ponto |
| `split` | `a`/`b` `{label,text,highlight,image,bg,color}` | tela dividida boato × fato, antes × depois |
| `quote` | `text`, `name`, `role`, `photo`, `highlight[]` | card de citação (só falas reais, com fonte) |
| `comment` | `keyword`, `avatar`, `placeholder` | caixa de comentário digitando a palavra-chave (CTA) |
| `chat` | `messages[{from: left/right, text}]`, `step`, `whatsapp` | conversa com "digitando…" |
| `reticle` | `box [x,y,w,h]`, `label` | mira de destaque sobre parte da imagem |
| `arrow` | `from [x,y]`, `to [x,y]` | seta apontando algo |

| `video` | `src` (mp4/mov), `style` (`card`, `circle`, `polaroid`, `full`), `w`, `h`, `start`, `speed`, `loop`, `audio`, `volume`, `label`, `angle` | vídeo dentro do vídeo (B-roll, registro) |
| `phone` | `src` (foto ou vídeo) ou `post{...}`, `w`, `start`, `audio` | celular mostrando o vídeo/publicação |
| `collage` | `items[]` (caminhos ou `{src, style, label, angle, ratio}`; vídeo também), `step`, `style`, `tape`, `w`, `layout` | colagem com fita adesiva, 1–6 peças |
| `sticker` | `emoji` ou `src` (PNG) ou `text` + `color`/`text_color`, `size`, `angle`, `wiggle`, `outline`, `bw` (recorte preto e branco, foto de jornal) | figurinha com contorno branco que balança |
| `scribble` | `kind` (`circle`, `underline`, `box`, `x`, `check`, `arrow`), `box [x,y,w,h]` (arrow: `[x0,y0,x1,y1]`), `color`, `width`, `dur` | rabisco de caneta desenhado na hora |
| `post` | `style` `post` (`name`, `verified`, `sub`, `avatar`, `image`, `ratio`, `text`, `likes`, `comments`) ou `news` (`source`, `text`, `highlight`, `image`, `date`, `color`) | card de publicação / manchete — só conteúdo real |
| `pins` | `pins[{x,y,label,color}]`, `step` | pinos de mapa caindo com onda |
| `calendar` | `month` (1–12 ou texto), `day`, `caption`, `color`, `w` | folhinha de calendário |
| `icons` | `items[{emoji ou src, label}]`, `cols`, `size`, `step` | grade de figurinhas com rótulo |
| `ring` | `value` (%), `label`, `size`, `dur` | anel de porcentagem |
| `ransom` | `text`, `size` (120), `step` (0,06 s por letra), `colors[]`, `seed` | letras recortadas de revista, cada uma numa caixinha de cor/fonte/inclinação diferente, entrando uma a uma (bom para números: "144 LITROS") |
| `cutstrip` | `text`, `size`, `dur` (1,1 s), `color`, `text_color`, `font` (`serif`/`head`/`body`), `angle` | tesoura ✂️ percorre o contorno pontilhado e a tira com a manchete "solta" do papel |
| `text` + `"typing": true` | `cps` | texto sendo digitado com cursor |
| `prompt` | `text`, `type_delay` (0,3), `type_time` (1,6), `placeholder`, `color` (botão), `width` | barra de pedido estilo assistente de IA digitando a frase; o botão de enviar acende e pulsa no fim |
| `pricetag` | `text`, `price`, `size`, `strike_at` (0,6 s), `x_mark` (true), `bg`, `angle` | etiqueta amarela riscada com X vermelho — **gancho contrário** ("ESPERAR A ELEIÇÃO pra ser ouvido" riscado) |
| `gauge` | `value` (0–100), `max`, `suffix`, `label`, `low`/`high` ("LENTO"/"RÁPIDO"), `size`, `dur` | velocímetro vermelho→amarelo→verde com ponteiro e número |
| `step` | `n`, `text`, `size`, `color` (bolinha), `bg` | passo numerado (bolinha azul + cartão branco); use 3 seguidos com `at` defasado |
| `badge` | `text`, `size`, `bg` (#111), `color` (#FFD700), `angle` | selo flutuante curto que balança ("SÓ VOCÊ ESCREVE", "TEM JEITO MAIS RÁPIDO") |
| `profile` | `handle`, `name`, `bio`, `avatar` (opcional), `stats` (só números reais), `button`, `tap_at`, `color` | tela de perfil com o dedo tocando SEGUIR → "SEGUINDO" (CTA de seguir no meio do vídeo) |
| `dm` | `title`, `names[]`, `select`, `send_at`, `button` | lista de envio por direct com o contato marcado e ENVIAR → ENVIADO ("Manda pra quem precisa") |
| `terminal` | `title`, `lines[]`, `step` (0,45 s), `dark`, `width` | janela de computador (3 bolinhas) com linhas sendo digitadas e "OK" verde — "o sistema resolveu" |

### Câmera, fundos e acabamento (por cena / globais)
- `"camera": [{"t":0,"zoom":1},{"t":3,"zoom":1.3,"x":0.3,"y":0.4}]` — aproximação suave para um ponto.
- `"punch": [1.2, 2.5]` — zoom seco nas batidas da fala.
- `bg.style`: `paper` (papel creme com meio-tom, use texto escuro com `"stroke": 0`), `neon` (preto com luzes se movendo, `colors`), `gradient` (`colors`),
  `newspaper` (página de jornal: `masthead`, `edition`), `kraft` (papel pardo com fibras), `lined` (folha de caderno),
  `cardstock` (cartolina na cor `color`: amarelo #E8C547, azul #1D2F78, vermelho #C73428…).
  `dots` (fundo claro pontilhado de tela de app, `color` #F5F3ED, `dot`, `dot_alpha`), `solid` (cor lisa `color`).
- Global `"stopmotion": 12` — a imagem muda só 12x por segundo e cada elemento treme 1–3 px (cara de animação feita à
  mão); a legenda continua fluida. Renderiza mais rápido. Use com transições `cut`.
- `captions.keywords: ["bairro", "foto"]` — essas palavras ficam sempre coloridas depois de faladas (`keyword_colors`,
  padrão amarelo #FFD700 e azul #3D8BFF), como nas legendas virais.
- `captions.style: "box"` — legenda numa tira de papel clara com a palavra falada marcada em vermelho (`mark`, `box_color`).
- `bg.video` aceita `start`, `speed`, `blur`, `dim`, `audio`, `volume`.
- Global `"grain": true` — granulação de filme por cima de tudo.
- Transições extras: `iris` (círculo abrindo), `swipe_up` (como rolar o feed), `zoom_in` (cena nova cresce do centro).

Sons automáticos: `pop` em cada entrada, `stamp` no carimbo, `tick` no contador, `type` na digitação,
`whoosh`/`glitch` nas transições, `scribble` (caneta) nos rabiscos. Desligue com `"sfx": false`.

## Estilo "colagem de papel" (referência: anúncio de @thiagoalvesia, dez/2026)
Técnica (não o conteúdo): tudo parece recortado e colado à mão.
- Fundos de papel trocando a cada cena, com corte seco: `newspaper` → `cardstock` amarelo → `lined` → `kraft` → `cardstock` azul.
- Gancho: manchete recortada com tesoura (`cutstrip`) sobre a página de jornal + carimbo (`stamp`) vermelho.
- Números grandes em letras de revista (`ransom`); rabisco vermelho (`scribble`) riscando o número "ruim".
- Pessoas em recorte preto e branco (`sticker` com `"bw": true`), ícones como figurinhas sem balanço (`"wiggle": false`).
- Globais: `"stopmotion": 12`, `"grain": true`, `captions.style: "box"`, `"progress_bar": false`.
- Paleta: creme #E9E3D3/#F4EFE4, preto #222120, vermelho #C73428, azul #1D2F78, amarelo #E8C547 (mistura bem com o verde da marca).
Exemplo completo: `examples/agua/narrado/03_economia_agua_colagem.json`.

## Estilo "tela de app" / fórmula viral (referência: @ninja.automacoes, dez/2026 — reels de 160–180 mil views)
Técnica (não o conteúdo): parece a tela de um aplicativo limpo explicando algo útil, com cortes a cada 1–2 s.
- Visual: fundo `dots` claro (#F5F3ED/#F5F5F7), texto preto #111 (`"stroke": 0`), azul #0055FF/#0066FF, destaques
  amarelo #FFD700 e laranja #E25C38; cartões brancos com sombra suave e cantos bem arredondados.
- **Roteiro em 6 batidas** (o que fez os dois vídeos mais vistos funcionarem):
  1. **Gancho contrário (0–2 s):** afirmação comum riscada (`pricetag`) ou medidor saindo do "LENTO" (`gauge`).
  2. **Promessa simples:** `title` "em 3 passos" + `badge` ("tem jeito mais rápido").
  3. **Passos numerados:** `step` 1, 2, 3 entrando um por vez; o pedido digitado na `prompt`.
  4. **Prova visual:** `terminal` marcando OK, `chart`/`gauge`/`counter` com número real e fonte.
  5. **CTA de seguir no meio** (≈ 60–70% do vídeo): cena azul com `profile` e o toque em SEGUIR.
  6. **CTA de compartilhar + comentar:** `dm` ("Manda pra quem precisa") e `comment` com a palavra (ex.: BAIRRO).
- Legenda: `captions.keywords` com 3–5 palavras-chave; `chunk` 3; transições `whip`/`zoom`/`slide` alternadas.
- Para a política: sem avatar sintético do vereador (use foto real em `profile.avatar` ou as iniciais), sem números
  inventados (`stats` só com dados reais), voz do locutor em 3ª pessoa.
Exemplo completo: `examples/viral/01_formula_viral.json` (narrado: `examples/viral/narrado.json`).
Para os efeitos em cima de **vídeo gravado** (texto atrás da cabeça, capa de revista etc.), veja `references/efeitos_fala.md`.

## Receitas rápidas
- **Verdade × boato (mandato):** `scoreboard` no topo → por rodada: `title` com a frase + `image` (print oficial) + `stamp` VERDADE/BOATO → `pill` com a fonte.
- **Como funciona (educação cívica):** `title` → `flow` de 3–5 passos → `checklist` → `comment` CTA.
- **Prestação de contas:** `counter` (número real) → `chart` bar comparando → `timeline` das etapas → `pill` fonte.
- **Montagem de fotos do bairro/evento:** fundo `image` desfocado + 3 `image` card em cascata com `label` do lugar.

## Regras para o nicho político
Fonte em toda afirmação com número (`pill` "FONTE: …"); prints só de documentos públicos; nunca colocar fala
inventada em `quote`/`chat` atribuída a pessoa real (o `chat` do exemplo é ilustrativo — deixe isso claro ou use
mensagens reais com autorização e sem dados pessoais). Ver `nicho_politico.md`.
