# Estilo do vídeo de referência — Anderson Sá (08/12/2026)

**Fonte:** vídeo de referência enviado por Aldo em 08/12/2026, edição caprichada do
mesmo evento do Reels v2 (apresentação do novo secretário de Turismo ao trade de
Praia do Forte e Imbassaí). Arquivo local (só referência, NÃO vai para o repositório):
`referencia/video-anderson-sa-08-12.mp4` — 26,5 s, 720x1280, 30 fps.

**Regra:** as técnicas abaixo são receitas reproduzíveis com as ferramentas da skill
(Pillow/ffmpeg/`animate.py`). Os textos do vídeo são citados como exemplo do que
aparece nele — não são demandas verificadas independentemente.

## Linha do tempo (26,5 s)

| Tempo | O que acontece |
|---|---|
| 0,0–3,0 s | Gancho cinético: título gigante sobre o vídeo em tela cheia |
| 3,0–6,5 s | Cartão de foto único + pílulas de legenda |
| 6,5–10,0 s | Cartões de foto duplos empilhados + pílulas de legenda |
| 10,0–17,5 s | Checklist animada 00/05 → 05/05 + pílula |
| 17,5–22,0 s | Cartão de foto nº 2 + bolha de comentário |
| 22,0–26,5 s | Caixa de pergunta + pílulas de CTA |

O chip de logo `aldo.bolinha` fica fixo no canto superior esquerdo o vídeo inteiro.
Cortes secos nas transições (3,0 / 6,5 / 10,0 / 17,5 s); as pílulas de legenda entram
linha a linha, no ritmo da fala. Áudio do vídeo de referência não analisado — os sons
("ding" por item marcado etc.) são sugestão da skill, com SFX sintetizado.

## Medidas

Todas as medidas abaixo estão em **1080x1920** (escala x1,5 das medidas lidas no
vídeo original, 720x1280). Cores foram amostradas dos quadros com Pillow.

## 1. Chip de logo `aldo.bolinha` (o vídeo inteiro)

- **O que é:** retângulo azul de cantos arredondados no canto superior esquerdo,
  com `aldo.` em branco bold + ponto verde + `bolinha` em azul escuro bold dentro de
  uma pílula branca.
- **Quando usar:** em todo Reels de mandato, como assinatura fixa (substitui o
  `@aldobolinha` solto no rodapé).
- **Especificação:** x 42–318, y 249–345 (largura ~276, altura ~84, raio ~20).
  Azul amostrado **~#1747C4** (azul royal, mais vivo que o marinho da marca
  #0A477D; o azul #0974E6 da pasta `marca/` é o mais próximo). Ponto verde #B2D24B.
  Texto em Poppins Bold, ~40 px.
- **Passos (Pillow):** `rounded_rectangle` azul; texto `aldo.` branco; círculo verde
  de ~16 px; pílula branca (`rounded_rectangle` + texto azul); colar no quadro com
  `paste` em (42, 249). Manter em todas as cenas, por cima de qualquer fundo.

## 2. Título cinético gigante (gancho, 0–3 s)

- **O que é:** três linhas centradas sobre o vídeo em tela cheia, levemente
  escurecido: `o turismo de` (serifa itálica branca, pequena) / `PRAIA DO FORTE`
  (sans condensada extra-bold branca, gigante) / `e Imbassaí em pauta` (serifa
  itálica verde).
- **Quando usar:** abertura de Reels de evento/visita — é o gancho. As três linhas
  entram juntas, palavra a palavra, nos 3 primeiros segundos.
- **Especificação:** `o turismo de` ~54 px, y ~375; `PRAIA DO FORTE` ~128 px,
  y ~420–570 (ocupa quase toda a largura, margem ~40 px de cada lado);
  `e Imbassaí em pauta` ~60 px, verde **#B2D24B** (amostrado ~#BED839), y ~585–645.
  Sombra suave preta atrás do texto branco para legibilidade sobre o vídeo.
- **Fontes — atenção:** o título gigante é uma sans **condensada** (estilo
  Oswald/Anton), não Poppins; as linhas itálicas são **serifa itálica** (estilo
  Playfair Display Italic). A skill hoje só tem Poppins (Bold/Regular/SemiBold) e
  DejaVu. Aproximações sem instalar nada: título com Poppins Bold em caixa alta
  (fica mais largo que o original); itálicos com `DejaVuSerif-Italic.ttf` do
  sistema. Para ficar idêntico, instalar Oswald Bold e Playfair Display Italic e
  apontar o caminho no roteiro (`"font": "/caminho/Oswald-Bold.ttf"`).
- **Passos (`animate.py`):** cena com `media` (o vídeo do evento), `media_dim` ~0,5,
  `text` em três linhas com `anim: words` e `highlight` na linha verde. A função
  `text_layer` já faz a entrada palavra a palavra.

## 3. Cartão de foto com cantos arredondados e sombra (3–6,5 s e 17,5–22 s)

- **O que é:** uma foto paisagem dentro de um cartão de cantos arredondados e sombra,
  centralizado, sobre o fundo desfocado da **mesma foto** preenchendo o quadro.
- **Quando usar:** para mostrar uma foto do evento sem deixar o quadro vazio nas
  laterais; o desfoque mantém o contexto sem distrair.
- **Especificação:** foto x 42–1038, y 495–1290 (largura ~996, altura ~795),
  raio ~36, sombra (deslocamento ~12 px, blur ~24, preto 40%). Fundo: a mesma foto
  em `cover` 1080x1920 + `GaussianBlur` (raio ~28) + brilho 0,55.
- **Passos (Pillow):** `cover(foto, 1080, 1920)` → blur + escurecer → colar a foto
  redimensionada para 996x795 com máscara de cantos arredondados + sombra desenhada
  antes. No `animate.py`, uma cena com `"media": "foto.jpg"` já faz o fundo com
  zoom lento; o cartão é um `overlay` com o PNG da foto já recortado (gerar o PNG
  com `rounded_rectangle` como máscara).

## 4. Cartões de foto duplos empilhados (6,5–10 s)

- **O que é:** duas fotos com borda branca e cantos arredondados, levemente
  rotacionadas em sentidos opostos e sobrepostas — efeito de pilha de fotos.
- **Quando usar:** quando há duas fotos do mesmo momento e uma só não conta a
  história; o empilhamento dá movimento sem precisar de vídeo.
- **Especificação:** cartão superior x ~135–1035, y ~300–720, rotação ~+2°; cartão
  inferior x ~135–1035, y ~660–1290, rotação ~−2°. Borda branca ~9 px, raio ~36,
  sombra. Fundo desfocado como na técnica 3.
- **Passos (Pillow):** para cada foto, criar o cartão (foto + borda branca +
  raio) num layer transparente maior que a foto, `rotate(±2, expand=True,
  resample=BICUBIC)` e colar com `paste` na posição. Ordem: cartão de baixo
  primeiro, o de cima por último.

## 5. Pílula de legenda (3–10 s e 22–26,5 s)

- **O que é:** pílula branca de cantos bem arredondados com uma frase curta em
  negrito, entrando linha a linha no ritmo da fala. A palavra-chave da frase vai
  em azul.
- **Quando usar:** para legendar a fala sem cobrir o vídeo — é a legenda
  palavra-por-palavra da skill, mas em pílulas separadas por linha.
- **Especificação:** altura ~84 px, raio 42, largura conforme o texto + 96 px de
  respiro, centralizada, y ~1320 (primeira linha) e ~1425 (segunda linha).
  Texto Poppins Bold ~44 px, preto; palavra-chave em azul **#1447C4**.
  Exemplos do vídeo: `Apresentação do novo` / `secretário de Turismo` (azul);
  `para o trade turístico` (`trade turístico` azul) / `de Praia do Forte e Imbassaí`;
  `Qual a maior demanda` / `do turismo aí? COMENTA` (`COMENTA` azul).
- **Passos (`animate.py`):** usar `anim: list` com o texto separado por `|` (um item
  por linha) — cada linha entra como uma pílula. A pílula em si é um
  `rounded_rectangle` branco desenhado atrás da linha, com a palavra de destaque
  em azul (ver `highlight` + a função `draw_checklist`, que já desenha pílula com
  `note_highlight`).

## 6. Checklist animada (10–17,5 s) — implementada em `animate.py`

- **O que é:** cartão escuro com título em dourado, contador `NN/TT` e itens que
  são marcados um a um (um por segundo), com destaque branco no item da vez e
  rodapé verde quando todos estão marcados. Abaixo do cartão, uma pílula resume.
- **Quando usar:** prestação de contas, cobranças levadas, lista de entregas —
  qualquer lista curta (3–6 itens) que mereça ser lida uma a uma.
- **Especificação (1080x1920):** cartão x 42–1038, y 465–1320 (5 itens), cantos
  arredondados raio 36, fundo **#16171C**, borda dourada **#F0C92A** deslocada
  (só aparece na direita e embaixo). Título em dourado bold ~54 px, contador
  cinza **#9CA3AF** ~48 px no canto superior direito. Linhas de item com 100 px
  de altura; checkbox quadrado 54 px, raio 14, contorno cinza 4 px; marcado:
  preenchimento verde-limão **#B2D24B** (amostrado ~#C1EC2A) + check preto
  desenhado; item da vez com destaque branco atrás (raio 22) e texto preto bold;
  item marcado (sem destaque) com texto branco bold; item pendente com texto
  cinza #9CA3AF. Texto dos itens: Poppins Bold ~46 px (reduz até 28 px se não
  couber). Rodapé `+ várias outras demandas` em verde, serifa itálica ~44 px,
  só quando todos marcados. Pílula abaixo: branca, texto preto bold ~44 px com
  palavra-chave azul #1447C4.
- **Itens que aparecem no vídeo de referência enviado por Aldo em 08/12/2026:**
  transporte da cooperativa local; radares da Seinfra no litoral; taxa de lixo;
  cobrança do IPTU; investimentos em novas áreas. (São itens que aparecem no vídeo
  de referência — não foram verificados independentemente.)
- **Ritmo observado:** cartão entra em ~10 s com `00/05`; um item por segundo
  (01/05 ~11 s, 02/05 ~12 s, 03/05 ~13 s, 04/05 ~14 s, 05/05 ~15 s); rodapé
  `+ várias outras demandas` entra em ~16 s; pílula `Várias demandas levadas pelo
  trade` fica visível de ~11 s até o fim da cena (~17,5 s).
- **Uso (`animate.py`):** cena com `"checklist": {"title": "...", "items": [...],
  "per_item": 1.0, "footer": "+ várias outras demandas", "note": "...",
  "note_highlight": ["trade"]}`. Função `Renderer.draw_checklist` (ver
  `scripts/animate.py`); cada marcação emite um "ding" sintetizado (ver
  `sfx_events`). Teste renderizado: `referencia/teste-checklist.mp4` (3 itens
  genéricos, 5 s) — ver `referencia/teste-checklist.json`.
- **Passos (Pillow, se for desenhar à mão):** retângulo dourado deslocado (+10, +10)
  atrás do cartão escuro; título + contador; por item: checkbox (contorno ou
  preenchimento + check desenhado com duas linhas), destaque branco no item da
  vez; rodapé só no fim; pílula branca abaixo com destaque azul.

## 7. Bolha de comentário (17,5–22 s)

- **O que é:** retângulo branco arredondado com avatar azul, texto cinza pequeno
  e `@handle` azul bold — imita um comentário do Instagram, como CTA de seguir.
- **Quando usar:** no meio/fim do vídeo, para pedir que acompanhem as cobranças
  no perfil. No vídeo, a foto some em ~20 s e a bolha fica sobre o vídeo em tela
  cheia até ~22 s.
- **Especificação:** x 60–810, y 1305–1410 (altura ~105), raio ~30. Avatar: círculo
  azul **#1249CA** Ø ~84 com `a.` branco bold. Texto `acompanhe as cobranças`
  cinza **#6B7280** ~36 px; `@aldobolinha` azul #1447C4 bold ~48 px, na linha de
  baixo.
- **Passos (Pillow):** `rounded_rectangle` branco; círculo azul + texto `a.`;
  duas linhas de texto ao lado. É a mesma construção da pílula (técnica 5), com
  avatar — reaproveitar o desenho da pílula e acrescentar o círculo.

## 8. Caixa de pergunta (22–26,5 s)

- **O que é:** pílula branca larga com avatar cinza, `você • agora` em cinza
  pequeno e a pergunta em preto bold, com coração de contorno à direita — imita
  a caixa de pergunta dos stories.
- **Quando usar:** fechamento com CTA de comentário ("deixa sua demanda aqui").
  Entra em ~22 s e fica até o fim; as pílulas de CTA entram em ~23 s.
- **Especificação:** x 142–960, y 375–495 (altura ~120), raio 60. Avatar: círculo
  cinza **#D1D5DB** Ø ~84. `você • agora` cinza #6B7280 ~36 px; `deixa sua demanda
  aqui` preto bold ~48 px. Coração de contorno cinza à direita (~50 px).
- **Passos (Pillow):** pílula branca; círculo cinza; textos; coração desenhado com
  dois arcos + triângulo (ou glifo `♡` em DejaVu Sans, que tem o glifo — Poppins
  não tem).

## O que NÃO copiar do vídeo de referência

- Os textos exatos das pílulas e da checklist são do vídeo — reutilizar a
  **técnica**, com os textos do mandato de cada novo vídeo.
- O vídeo de referência é material interno de Aldo (`.mp4` em `referencia/`) e
  **não vai para o repositório** (o repo é público; só arquivos de texto sobem).
