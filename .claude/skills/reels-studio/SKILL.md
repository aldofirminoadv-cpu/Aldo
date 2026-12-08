---
name: reels-studio
description: Estúdio de Reels de ponta a ponta, ajustado para o mandato do vereador Aldo Bolinha (@aldobolinha, nicho político) — pesquisa o que está em alta no Instagram (Apify) e nos perfis de referência, cria roteiros com gancho, gera vídeos animados com efeitos (estilo explicativo em camadas narrado por IA, misturando colagem de fotos, figurinhas, vídeo dentro do vídeo/celular, prints de publicação, rabiscos à mão, mapa com pinos, zoom de câmera, fluxograma, linha do tempo, carimbos, contador odômetro, gráficos, tela dividida boato × fato, caixa de comentário digitando e legenda palavra a palavra; parede de tijolos sendo construída e quebrando, cachoeira, água enchendo a tela, chuva, texto 3D, contador, confete, glitch, transições com som), edita vídeos enviados pelo usuário (corte, 9:16, legendas, gancho, CTA, trilha; efeitos com recorte da pessoa por IA: texto atrás da cabeça, capa de revista, quebra de moldura, contorno rabiscado, holofote, cartões de vidro, tela dividida, zoom em soco), estilo "tela de app" viral (gancho riscado, passos numerados, barra de pedido digitando, CTA de seguir e de direct), escreve legenda + hashtags e agenda/publica no Instagram, TikTok, YouTube Shorts e Facebook (Metricool ou Picsart), depois mede os resultados e ajusta. Use sempre que o usuário pedir para criar, editar, animar ou postar vídeo/Reel/Short/TikTok, descobrir tendências ou virais do nicho, montar calendário de vídeos, ou crescer seguidores e engajamento com vídeo.
---

# Reels Studio

Objetivo: transformar tendências reais do nicho em vídeos curtos próprios, publicá-los no melhor horário e aprender com os números a cada ciclo. Fale com o usuário em português do Brasil.

## Ferramentas que esta skill usa

| Etapa | Ferramenta principal | Alternativa |
|---|---|---|
| Tendências | `mcp__Meu_Apify__apify--instagram-reel-scraper`, `...instagram-profile-scraper`, `get-dataset-items` | busca web |
| Animação | `scripts/explainer.py` (estilo explicativo/notícia) e `scripts/animate.py` (efeitos 3D, parede, água) — locais, grátis | Picsart scenes (`picsart_scene_*`), Adobe `animate_design` |
| Edição de vídeo enviado | `scripts/edit_video.py` (ffmpeg) | Adobe `video_create_quick_cut` / `video_resize`, Picsart `picsart_media_reframe_video` |
| Legendas automáticas | `picsart_media_transcribe` → gerar `.srt` | usuário fornece o texto |
| Publicação | Metricool `createScheduledPost` + `getBestTimeToPostByNetwork` | Picsart `picsart_social_post_preview` |
| Resultados | Metricool `getAnalyticsDataByMetrics` | Apify no próprio perfil |

Carregue as ferramentas MCP com `ToolSearch` (`select:<nome>`) antes de usar. Se uma não estiver conectada, diga qual falta e siga com a alternativa.

## Regras que não mudam

1. **Inspiração, não cópia.** Tendências servem para extrair *formato, gancho, ritmo, tema e áudio*. Nunca baixe nem reposte vídeo de terceiros, nem reutilize trechos, rosto ou marca de outra pessoa. O vídeo final é sempre conteúdo original do usuário.
2. **Publicar exige aprovação.** Antes da primeira publicação de cada vídeo, mostre: arquivo final (ou quadro de capa), legenda, hashtags, rede(s) e horário — e espere o "ok". Só publique sem confirmar se o usuário ativou explicitamente o *modo piloto automático* para aquele lote (ver `references/publicacao.md`); registre isso e ainda assim envie o resumo do que foi agendado.
3. **Declarar IA.** Vídeos gerados ou muito alterados por IA vão com `isAiGenerated: true` (Instagram), `isAigc: true` (TikTok), `isAiGeneratedContent` (YouTube) quando o conteúdo for sintético/realista.
4. **Custos.** Apify, transcrição e recursos do Picsart podem gastar créditos. Diga antes quando uma etapa for paga (ex.: `includeTranscript`, `includeDownloadedVideo`) e prefira a opção grátis/local quando der o mesmo resultado.
5. **Nada de promessas falsas** de seguidores ou números garantidos. Fale em hipóteses testáveis.
6. **Conteúdo político:** só fatos verificáveis (conferir com o usuário/fonte oficial), nada de deepfake ou fala/rosto sintético de pessoa real, sem pedido explícito de voto fora do período eleitoral, sem recursos da Câmara em conteúdo pessoal. Detalhes em `references/nicho_politico.md`.

## Perfil do criador e identidade visual
**Marca do Aldo:** tudo em `marca/` — leia `marca/README.md` (cores, fonte Poppins, logos, os 5 pilares com frases oficiais e ícones, catálogo de fotos com e sem fundo e para que serve cada pose). Em todo vídeo do mandato use `"theme": "aldo"` e arquivos `marca:...` (ex.: recorte dele como `sticker`, ícone do pilar do tema como selo, logo na tela final). Fotos novas que o usuário mandar: `python3 scripts/cutout.py foto.jpg --nome roupa_pose` (guarda original + recorte sem fundo) e acrescente ao catálogo. Exemplo completo com a marca: `examples/marca/01_cinco_pilares.json`.


O perfil já preenchido está em `perfil_criador.md` (nesta pasta da skill) — leia no início de toda execução, junto com `references/nicho_politico.md` sempre que o conteúdo for do mandato. Se faltar algo ou for outro criador, pergunte de uma vez só e salve:
- @ do perfil e redes onde publica
- nicho e público-alvo; objetivo (seguidores, vendas, autoridade)
- 3–10 perfis de referência/concorrentes
- tom de voz, cores da marca (hex), fonte preferida
- frequência desejada e fuso horário
- se pode aparecer rosto/voz; se quer piloto automático

Use `templates/perfil_criador.md` como modelo. Leia esse arquivo no início de toda execução.

## Fluxo principal

### 1. Radar de tendências
Detalhes em `references/tendencias.md`. Resumo:
1. Rode `apify--instagram-reel-scraper` com os perfis de referência do `perfil_criador.md` (políticos nacionais + vereadores/prefeitos de cidades parecidas + criadores de edição; descubra novos via `relatedProfiles`) (`resultsLimit` 20–30, `onlyPostsNewerThan: "14 days"`, `skipPinnedPosts: true`). Busque seguidores com `apify--instagram-profile-scraper` para cada perfil.
2. Salve os itens em JSON e rode:
   `python3 scripts/rank_trends.py dados.json --followers seguidores.json --md tendencias.md`
3. Entregue ao usuário: top 5 formatos que estão funcionando, os ganchos, áudios e hashtags recorrentes, duração ideal, e **3–5 ideias de vídeo adaptadas ao nicho dele** (com gancho escrito).

### 2. Roteiro
Para cada ideia aprovada, escreva (ver `references/roteiro.md`):
- **Gancho (0–2 s)** — texto na tela + fala; uma promessa ou tensão concreta.
- **Desenvolvimento** — 3 a 5 batidas curtas, uma ideia por tela, troca visual a cada 1,5–3 s.
- **Payoff + CTA** — pedir *salvar*, *compartilhar* ou *comentar palavra-chave* (comentário e compartilhamento pesam mais que curtida).
- Duração alvo = mediana dos melhores do nicho (normalmente 7–30 s).

### 3A. Vídeo animado (sem gravar)
Escolha o motor pelo formato:
- **Explicativo / notícia / prestação de contas — o estilo "IA explicando com tudo misturado"** (referência @renatomorais.ai): `scripts/explainer.py`. Junta colagem de fotos, figurinhas (emoji, PNG recortado, palavras), vídeo dentro do vídeo e no celular, prints de publicação/manchete, rabiscos à mão, fluxograma, linha do tempo, mapa com pinos, calendário, contador, gráficos, boato × fato, chat, caixa de comentário, zoom de câmera e legenda palavra a palavra. **Siga a tabela "Direção de montagem" de `references/explainer.md`**: um recurso diferente a cada frase, em camadas defasadas, transições alternadas. Exemplos: `examples/explainer/02_praia_limpa_mix.json` (mistura completa) e `01_caminho_da_demanda.json`.
  - Narração por IA: escreva a fala de cada cena em `say` e rode `scripts/narrate.py roteiro.json -o roteiro_narrado.json` (voz neural pt-BR grátis via `edge-tts`, cenas se ajustam à fala, legenda sincronizada). Sem acesso ao edge-tts: `--engine kokoro` (voz local; locutor sempre em 3ª pessoa). Com gravação do próprio vereador: `--audio voz.mp3`. Trilha de fundo original: `scripts/trilha.py -o trilha.m4a --dur <s> --clima animado|calmo|tenso`.
  - Variação "colagem de papel" (jornal, kraft, caderno, letras de revista, tesoura recortando a manchete, stop-motion): seção "Estilo colagem de papel" de `references/explainer.md`.
  - Variação "tela de app" / fórmula viral (gancho contrário riscado, passos numerados, barra de pedido digitando, CTA de seguir no meio, envio por direct, "Comenta PALAVRA"): seção "Estilo tela de app" de `references/explainer.md`, exemplo `examples/viral/01_formula_viral.json`.
  - Ritmo: elemento novo a cada 1–3 s, micro-CTA `comment` por volta de 7–10 s, `pill` com a fonte em todo número.
- **Impacto / emoção / campanha** (parede de tijolos, água, cachoeira, texto 3D, confete): `scripts/animate.py`, passos abaixo.
- Os dois geram MP4 1080×1920 e podem ser juntados com `ffmpeg -f concat` (ex.: abertura com `wall_break` + corpo explicativo).

1. Converta o roteiro em `storyboard.json` (modelos: `examples/politico/01_mandato_em_acao.json`, `examples/verao-lixo/*.json`, `templates/storyboard_exemplo.json`). Use cores e @ do perfil; `highlight` nas palavras-chave; varie `anim` (`words`, `pop`, `slide_up`, `typewriter`, `zoom`, `list`, `3d`, `counter`) e use **efeitos e transições** do catálogo `references/efeitos.md` (`bricks_build`, `wall_break`, `waterfall`, `water`, `rain`, `confetti`, `shine`, `shake`, `glitch`, `slide`, `zoom`, `flash`). Regra de ritmo: um efeito "grande" (parede, água) a cada 2–3 cenas; nas outras, transições rápidas. Fotos/vídeos do usuário entram como `media` ou `overlay`.
2. Confira antes de renderizar tudo:
   `python3 scripts/animate.py storyboard.json -o x --contact-sheet folha.png` (o `explainer.py` aceita as mesmas opções) (quadros-chave de cada cena e transição) ou `--preview-frame 1.0 previa.png` — abra a imagem e verifique legibilidade/corte.
3. Renderize: `python3 scripts/animate.py storyboard.json -o reel.mp4`
   Economia de modelo (opcional): Sonnet como modelo principal, Opus como conselheiro (`/advisor opus`) e Haiku para tarefas pequenas (ex.: explorar arquivos). No teste da Anthropic citado pelo @ninja.automacoes (03/12/2026): +2,7 pontos e 11,9% menos custo por tarefa — não verificado por nós.
4. Para efeitos fotorrealistas (cachoeira/parede filmadas, B-roll gerado por IA) veja a seção final de `references/efeitos.md`. Para personagens/cartoon, use as cenas do Picsart: leia `picsart_scene_capabilities` e `picsart_scene_recipe`, monte com `picsart_scene_apply_template/patch`, valide e exporte com `picsart_scene_export` (consome créditos — confirme).

### 3B. Vídeo enviado pelo usuário
1. Inspecione: `ffprobe` (duração, resolução, áudio). Para escolher os melhores trechos, extraia quadros (`ffmpeg -vf fps=1/2,scale=270:-1,tile=4x4`) e olhe, ou use `picsart_media_screen_moments` / `picsart_media_transcribe`.
   **Estilo da casa ("edita o meu assim"):** guarde 3–5 Reels do próprio Aldo que mais performaram (ver `perfil_criador.md`) como referência de estilo e, ao editar, peça a edição a partir deles, em vez de descrever o estilo do zero a cada vídeo.
2. Legendas: transcreva (Picsart `picsart_media_transcribe`) e escreva um `.srt` com frases de no máximo ~5 palavras por bloco, revisando ortografia. Ver `references/edicao.md`.
3. Edite:
   ```
   python3 scripts/edit_video.py bruto.mp4 -o reel.mp4 --start 1.2 --end 28 --speed 1.05 \
     --hook "Ninguém te conta isso sobre X" --srt legendas.srt \
     --cta "Comenta EU QUERO" --handle @perfil --music trilha.mp3 --music-volume 0.15
   ```
   `--reframe blur` (padrão) mantém o vídeo horizontal inteiro com fundo desfocado; `crop` preenche a tela cortando as laterais.
   **Efeitos sobre a pessoa falando** (recorte automático por IA local): `scripts/efeitos_fala.py efeitos.json -o reel.mp4` — texto atrás da cabeça, capa de revista, quebra de moldura, contorno rabiscado, holofote, cartões de vidro sobre o ombro, tela dividida com gráfico, quadro flutuante, zoom em soco/que atravessa, cor de cinema, barra de pedido, legenda gigante, selo, lista "neste vídeo" e legendas com palavras-chave coloridas. Ver `references/efeitos_fala.md` (catálogo, receitas e ordem de uso). Rode primeiro o `edit_video.py` (corte/legenda simples) ou use o bruto direto.
4. Vários clipes: edite cada um e junte com `ffmpeg -f concat` (ver `references/edicao.md`).
5. Revise 2–3 quadros (início com gancho, meio com legenda, fim com CTA) antes de mostrar ao usuário.

### 4. Legenda, hashtags e capa
- Primeira linha da legenda = reforço do gancho (aparece antes do "mais").
- Corpo curto com valor + pergunta para gerar comentário; CTA claro.
- CTA de comentário com palavra-chave: "Comenta BAIRRO", "Comenta SAÚDE" etc. — só use se o gabinete conseguir responder os comentários; promessa sem resposta vira promessa vazia.
- 3–8 hashtags: mistura de nicho específico + médias das tendências; nada de hashtag genérica gigante.
- Capa: gere um quadro com o gancho (`--preview-frame` ou `ffmpeg -ss`) ou use `videoCoverMilliseconds`.
- Se a skill `anthropic-skills:skill-instagram` estiver disponível, use-a para refinar legenda e tirar "cara de IA".

### 5. Publicação
Ver `references/publicacao.md` (JSON pronto para Metricool, hospedagem do arquivo, horários).
1. `getBrandSettings` → `blogId` e fuso. 2. `getBestTimeToPostByNetwork` para a semana. 3. O arquivo precisa de URL pública (Picsart `picsart_upload_local_files`/drive, Google Drive vinculado ao Metricool, ou outro host que o usuário indicar). 4. Mostre o resumo e peça aprovação. 5. `createScheduledPost` com `instagramData.type: "REEL"` (ou `TRIAL_REEL` para testar com não seguidores). Para TikTok/Shorts/Facebook Reels, inclua os providers no mesmo post. 6. Devolva os `plannerUrl`.
7. Repost no segundo horário de pico (opcional, teste A/B de horário): republicar o mesmo Reels no dia seguinte em outro horário de pico e comparar views e comentários por palavra-chave.

Sem Metricool: `picsart_social_post_preview` abre a prévia em que o próprio usuário clica em Postar/Agendar.

### 6. Medir e ajustar (a cada 7 dias)
- Puxe métricas dos posts publicados (Metricool `getAnalyticsAvailableMetrics` → `getAnalyticsDataByMetrics`, ou Apify no próprio @).
- Compare cada vídeo com a mediana do perfil: views, retenção/tempo médio se disponível, salvamentos, compartilhamentos, seguidores ganhos, comentários por palavra-chave (métrica do CTA).
- Registre em `historico_conteudo.md` (data, formato, gancho, duração, áudio, resultado) e diga o que repetir, o que mudar e qual será o próximo teste (um variável por vez: gancho, duração, formato, horário).

## Rotina automática (opcional)
Se o usuário quiser recorrência, proponha uma tarefa agendada semanal (`mcp__claude-code-remote__create_trigger`) que executa: radar de tendências → 3 roteiros → vídeos animados → agendamento como **rascunho** (`draft: true`) ou para revisão, enviando o resumo. Só use agendamento direto (`draft: false`) com piloto automático explicitamente ativado.

## Entregáveis em cada execução
- `tendencias.md` (quando houver pesquisa)
- vídeo(s) final(is) `.mp4` 1080×1920, H.264/AAC, ≤ 90 s
- legenda + hashtags prontas para copiar
- links do agendamento (ou a prévia de postagem)
- próxima ação sugerida
