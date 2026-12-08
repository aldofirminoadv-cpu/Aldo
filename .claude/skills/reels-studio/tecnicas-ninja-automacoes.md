# Técnicas de @ninja.automacoes adaptadas à reels-studio

**Fonte:** levantamento completo do perfil público @ninja.automacoes
(Matheus Pessoa | Automação e IA, 41.613 seguidores, bio: "Faturei R$1MM sozinho,
com agentes de IA — Te ensino a publicar conteúdo todo dia no automático").
**Lidos:** 80 posts únicos (75 vídeos e 5 carrosséis), de 15/08/2025 a 08/12/2026,
legendas e descrições armazenadas de todos os vídeos.
**Regra:** adotar a técnica, nunca copiar o conteúdo dele. Tudo abaixo é resumo
com palavras próprias; nomes de ferramentas e trechos curtíssimos são citados
só quando necessário. Afirmações de desempenho dele são atribuídas a ele,
não verificadas por nós.

> Atenção: o perfil dele vende um pacote próprio (a "Fábrica de Conteúdo").
> O que vale para a reels-studio é o **método** (fluxo, efeitos, ganchos,
> storyboard numerado, ferramentas abertas), não a compra do pacote dele.
> Onde a reels-studio já faz o mesmo com scripts locais e gratuitos, isso
> está marcado.

---

## 1. O formato que ele repete em quase todo vídeo

Estrutura observada nas legendas e nas descrições dos vídeos:

1. **Gancho nos primeiros segundos** — uma promessa ou tensão concreta,
   dita na fala, escrita na tela e mostrada na imagem ao mesmo tempo.
2. **Prova "antes e depois"** — o mesmo clipe antes e depois da edição,
   ou um número concreto (ex.: bruto de 1 min 32 s virando 10 s prontos;
   417 de 417 quadros idênticos no teste dele).
3. **Lista numerada na legenda** — passos, efeitos ou ferramentas, um por linha.
4. **CTA de comentário com palavra-chave** — "Comenta QUERO / PEDIDOS / SOM"
   e o link chega no direct (ele avisa que é preciso estar seguindo para
   receber).
5. **Aviso de isenção** — "Não temos ligação com o projeto/autor" e
   "Use em sites seus ou com permissão".
6. **Transparência de custo** — diz o que é grátis, o que é pago e quanto
   custou aquele vídeo; e **declara o uso de IA** ("A voz deste vídeo é
   feita com IA", "Rosto, voz e cenários criados com IA").

**Adaptação para Aldo:** o mesmo esqueleto serve para prestação de contas —
gancho ("Ninguém te conta o que aconteceu com essa indicação"),
antes/depois (a rua antes e depois da obra, a demanda e a resposta),
lista numerada na legenda (o que foi pedido, o que foi protocolado, o
próximo passo) e CTA de comentário ("Comenta o bairro"). A declaração de
IA já é regra da skill; manter.

## 2. Gancho: o método Triple Hook (carrossel, 08/12/2026)

Três passos, nesta ordem:

1. **Contexto** — a primeira linha diz do que o vídeo é. Na fala, na imagem
   ou no texto, de preferência nos três ao mesmo tempo.
2. **Curiosidade** — deixa a pessoa curiosa numa direção, para ela querer
   ouvir mais.
3. **Virada** — diz algo que tira a pessoa dessa direção e a joga por outro
   caminho, "como quem puxa o anzol para o outro lado".

**Adaptação para Aldo:** exemplo de gancho de mandato no modelo —
contexto: "Pedi o asfalto do Curralinho na Câmara";
curiosidade: "e a resposta veio mais rápido do que eu esperava";
virada: "mas não foi a Prefeitura que resolveu — foi o morador que...".
A skill já pede gancho em 0–2 s; o Triple Hook dá o **como** escrever:
contexto + curiosidade + virada, nos três canais (fala, imagem, texto).

## 3. Fluxo de edição por pedidos (o "método Fábrica")

O fluxo que ele ensina, em 5 passos (carrossel, 23/11/2026):

1. **3 pastas** — vídeo bruto, referência e Reel pronto.
2. **Instalar as ferramentas** — colar um pedido no Claude Code ou no Codex
   e ele instala e testa tudo.
3. **Ensinar o estilo** — mandar um Reel de que se gosta e o agente copia
   dele o corte, a legenda, o layout e as animações.
4. **Soltar o vídeo bruto** — corte, legenda e animação com um pedido só,
   em português.
5. **Aprovar o storyboard** — lista numerada do que entra no vídeo,
   antes de exportar. Correções pelo número ("corrige o 3").

Versão em 6 passos para Reels animados (vídeo, 08/12/2026): baixar o app
do Claude Code (não o navegador), soltar a pasta da skill em Downloads,
abrir um chat local naquela pasta, pedir "instale o que falta",
dar o comando em uma linha e ajustar pelo número.

**Adaptação para Aldo:** a reels-studio já tem `scripts/edit_video.py`,
`animate.py` e `explainer.py` locais; o que falta incorporar é o
**ritual**: pastas padronizadas por vídeo, storyboard numerado antes de
renderizar e correção por número. Isso reduz retrabalho e deixa a revisão
do Aldo objetiva ("troca o 2, mantém o resto").

## 4. Editar por referência ("edita o meu assim")

Técnica repetida em vários vídeos (19 e 20/10/2026): mostrar um Reel de
referência ao agente e pedir "edita o meu assim". O agente lê o estilo
(legenda, cor, zoom) da referência e aplica ao vídeo do usuário.

**Adaptação para Aldo:** já é o uso que ele faz com os Reels de
@thiagoalvesia e @ninja.automacoes. Formalizar na skill: guardar 3–5
Reels de referência do próprio Aldo (os que mais performaram) como
"estilo da casa" e pedir a edição sempre a partir deles, em vez de
descrever o estilo do zero a cada vídeo.

## 5. Catálogo de efeitos (o que mais aparece)

Efeitos que ele demonstra repetidamente, todos pedidos em português ao
agente (o número total varia entre os posts: "mais de 100", "195" e
"mais de 200" — não verificado qual é o exato):

- **Zoom que atravessa / zoom dinâmico / zoom em soco** — aproximação
  rápida no momento da ênfase.
- **Órbita** — a câmera gira ao redor do assunto.
- **Tela verde** — troca o fundo.
- **Recorte de papel / colagem** — elementos com textura de papel.
- **Mundo de interface** — o vídeo vira tela de app.
- **Quebra de moldura** — elemento sai da borda do vídeo.
- **Texto adesivo / letra de vidro / legenda gigante** — texto grande,
  com destaque, palavra por palavra no tempo da fala.
- **Antes e depois** — tela dividida com o antes e o depois.
- **Balão de comentário / caixa de comentário digitando** — comentário
  aparecendo como se fosse digitado.
- **Carimbo / contador / enquete / ilha dinâmica / sticker que salta** —
  selos e elementos que entram com movimento.
- **Capa de revista / mockup de celular / galeria / parede de manchetes** —
  enquadramentos que dão contexto visual.
- **Gancho cinético / barra de prompt** — texto em movimento no gancho
  e barra de pedido sendo digitada.
- **Palavra atrás da cabeça / cartões por cima do ombro / gráfico animado /
  correção de cor / tela dividida** — efeitos sobre a pessoa falando.
- **Profundidade / cards animados** — camadas que dão sensação de 3D.

**Adaptação para Aldo:** a skill já tem boa parte disso em
`references/efeitos.md` e `references/efeitos_fala.md`. O acréscimo é
**pedir os efeitos pelo nome, em português, um por comando** ("põe
legenda gigante", "põe zoom que atravessa no segundo 3"), em vez de
"edita esse vídeo" genérico — segundo ele, o pedido vago é o motivo de
o agente "editar mal". E manter a regra de ritmo da skill: um efeito
grande a cada 2–3 cenas, transições rápidas nas demais.

## 6. Legenda, corte e som

- **Cortar silêncio e erros primeiro.** Exemplo dele: a mesma frase dita
  sete vezes, bruto de 1 min 32 s, vídeo pronto de 10 s (17/10/2026).
- **Legenda palavra por palavra**, sincronizada com a fala, com palavras-chave
  coloridas; blocos curtos (a skill já limita a ~5 palavras por bloco).
- **Som é o ponto fraco da edição por IA**, segundo ele (30 e 31/10/2026).
  Três ferramentas gratuitas que ele indica para resolver:
  - **Openverse API** — mais de 5,2 milhões de áudios livres; o agente
    busca e baixa sozinho.
  - **Real SFX** — analisa a linha do tempo, detecta os momentos que
    pedem som e coloca o efeito no quadro exato.
  - **Earshot 0.3** — código aberto; cria efeito sonoro novo a partir
    de um pedido em texto, quando a biblioteca não tem o que precisa.
- **Trilha original gerada por código** já existe na reels-studio
  (`scripts/trilha.py`); o acréscimo aqui é o **efeito sonoro pontual**
  (whoosh, batida, selo) no momento certo da linha do tempo.

## 7. Roteiro por IA no jeito de falar (skill Roteirista)

Skill gratuita dele: escreve gancho, fala, chamada e legenda "no seu jeito
de falar". O usuário deixa o e-mail na página e baixa
(fabrica.ninjadasautomacoes.com.br/roteirista).

**Adaptação para Aldo:** a reels-studio já escreve roteiros; o ponto a
incorporar é **aprender o jeito de falar do Aldo** — guardar 3–5 falas
reais dele (de vídeos que performaram) como referência de tom e pedir
que todo roteiro novo soe como ele, em vez de texto genérico. Sem
imitar a voz dele com IA (regra eleitoral da skill: narração sempre em
terceira pessoa, nunca se passando por ele).

## 8. Reanimate — reconstruir animação em código

Skill gratuita e de código aberto (MIT) para o Claude Code (vídeo,
02/12/2026, reel Dgd5i_KBlNx): reconstrói uma animação em código, grava
a própria cópia e compara com o original, em geral de duas a cinco
rodadas. No teste do próprio autor, na Vercel Toolbar, 417 de 417
quadros saíram idênticos. Funciona com site no ar, gravação de tela,
MP4, GIF ou Lottie; pede Bun 1.1 ou mais novo, no macOS ou Linux.
Usar só em sites próprios ou com permissão.

**Adaptação para Aldo:** já anotado em `reanimate-nota.md` (08/12/2026).
Uso prático: refazer animações de referência (ex.: estilo "tela de app",
colagem, explicativo animado) com os textos, cores e imagens do mandato,
sem copiar o conteúdo de terceiros.

## 9. Outras ferramentas citadas (com fonte e uso)

| Ferramenta | Para que serve (segundo ele) | Fonte | Observação para Aldo |
|---|---|---|---|
| Claude Code | "Cérebro": edita, anima, roteiriza; plano pago (~R$ 110/mês) | vários vídeos | Já é a base da reels-studio |
| Codex (OpenAI) | Alternativa ao Claude Code para rodar a Fábrica | 23/11/2026 | Alternativa, não prioridade |
| Sonnet + Opus advisor | Sonnet como modelo principal, Opus como conselheiro (`/advisor opus`); Haiku para tarefas pequenas (agente Explore). No teste da Anthropic citado por ele: +2,7 pontos e 11,9% menos custo por tarefa | 03/12/2026 | Economia de custo; vale testar no fluxo de renderização |
| HyperFrames | HTML vira vídeo | 28/11/2026 | Útil para capas e telas com dados (ex.: números da indicação) |
| GSAP skills | Easing e timelines certas | 28/11/2026 | Para animações com movimento suave |
| Blender Skills (94 skills) + BlenderMCP | Claude Code controla o Blender: modelos 3D, texturas, animações; precisa Blender 3.0+ e uv | 06/12/2026 | Opcional; só se for fazer 3D (ex.: maquete do complexo esportivo) |
| Video Shotcraft | Promo de produto editada shot a shot; usa Remotion (licença paga para empresa) | 28/11/2026 | Formato "um plano por frase" para prestação de contas |
| Remotion | Animar vídeo por código | 23/07/2026 | Já citado na skill; manter como motor de animação |
| ffmpeg | Editar vídeo localmente, sem gastar crédito | 23/07/2026 | Já é a base do `edit_video.py` |
| Whisper | Transcrever/ouvir áudio, grátis | 23/07/2026 | Alternativa local de transcrição |
| Chromium | Assistir a vídeo (video-use), grátis | 23/07/2026 | Para o agente "ver" referências |
| ElevenLabs v4 | Clone de voz com 10 s de áudio; 90+ idiomas; marca risada/sussurro no texto; nº 1 no ranking da Artificial Analysis (segundo ele); link de afiliado (#publi) | 02/10/2026 | **Não usar para imitar a voz do Aldo** (regra eleitoral); só voz de locutor em 3ª pessoa, como a skill já prevê com Kokoro/edge-tts |
| HeyGen (6 Turbo) | Avatar de IA e skill website-to-hyperframes (página vira motion de 20 s em ~13 min) | 07/12/2026, 15/10/2026 | Assinatura à parte; avatar só com autorização e sem se passar por pessoa real |
| Higgsfield | Gráficos + b-roll gerados; ~R$ 82/mês no stack dele | 23/07/2026 | Assinatura à parte; B-roll gerado para cenas que não foram filmadas |
| PhoneBox | Celular Android velho vira painel de mesa (botões, timer, agenda, música, monitorar PC, aprovar comandos do Claude Code com um toque); grátis, MIT, de Ersin Koç | 01/12/2026 | Produtividade do gabinete, não edição; 120+ widgets, 30 páginas prontas |
| BLA | Planta chaves falsas e código isca no build para IA que tentar clonar o app perder tempo; grátis, MIT; existe ferramenta de terceiros que diz desfazer a proteção — tratar como obstáculo, não cadeado | 07/12/2026 | Segurança de app; fora do escopo da skill |
| Google (Pomelli, Stitch, Gemini Notebook, Antigravity, AI Studio) | Ferramentas de IA grátis para começar (posts a partir do link do site, design de app/site, respostas a partir de anotações/PDFs, agentes que programam, teste de modelos) | 30/11/2026 | Stitch tem limite de uso; Antigravity tem cota semanal no grátis |
| n8n | Automação: disparo de WhatsApp, resposta a comentários, relatórios de Meta Ads, contratos, CRM | vários (ago–nov/2025) | Para a rotina do gabinete (responder comentários, relatórios), não para editar vídeo |
| Apify | Pesquisa de transcrições e raspagem de Instagram | 23/07/2026 | Já é a fonte de tendências da skill |
| yt-dlp | Capturar footage | 23/07/2026 | Só de fontes com permissão |
| Vercel / Resend / Notion | Landing pages, captura/envio de e-mail, calendário de conteúdo | 23/07/2026 | Infraestrutura de publicação |
| Edits app | Legendas e ajustes, grátis | 23/07/2026 | Alternativa rápida no celular |
| Plugins Claude Code | Ponytail, Unslop, Elephant-Goldfish Model, Agent Reach (pede login no Reddit e no X), Claude Code Setup (oficial) | 04/12/2026 | Todos de código aberto, cada um com seu comando de instalação |
| Cursos com selo | AI Fluency (Anthropic), AI Foundations (OpenAI), Generative AI Fundamentals (Google), Artificial Intelligence Fundamentals (IBM); selos de conclusão, não provas supervisionadas | 05/12/2026 | Formação; o do Google e o da IBM têm versão em português |
| YouTube skills (Jake Schincariol) | 11 skills grátis e abertas: roteiro com cinco ganchos, conferência de título e thumbnail, lista de cortes, triagem de comentários, plano do mês, auditoria do canal; nada é publicado sozinho | 27/11/2026 | O modelo "roteiro com cinco ganchos" e "lista de cortes" vale para Reels longos |
| cleanyourtv | Limpa TV Android/Google TV (tira propaganda, apps inúteis, rastreadores); grátis, 50 mil+ estrelas no GitHub | 04 e 05/11/2026 | Fora do escopo |
| Troco.dev | Só citado ("Acessa lá em troco.dev"), sem descrição na legenda | 18/06/2026 | **Não verificado** — não incluir na skill sem checar |

**Custos do stack dele (23/07/2026, não verificados):** cerca de R$ 192/mês
com planos gratuitos, perto de R$ 330/mês adicionando Premiere Pro no
lugar do Edits app e do Higgsfield. Claude Code R$ 110; Higgsfield R$ 82;
o resto R$ 0 na conta dele.

## 10. Cadência e repetição (o que os números mostram)

- **Posta quase todo dia**, geralmente em dois horários: manhã (~07h) e
  tarde (~13h–14h, às vezes 17h). Vários vídeos são **repostados no dia
  seguinte no outro horário, com a mesma legenda** (ex.: 04 e 05/11,
  08 e 09/11, 14 e 15/11, 16 e 17/11, 28 e 29/10) — mesma peça, dois
  horários de pico.
- **Vídeos de maior engajamento** no período lido: PhoneBox (01/12, 6.487
  curtidas, 7.552 comentários), Wi-Fi com Claude (26/11, 5.881 curtidas),
  plano Ultra grátis (29/11, 785 curtidas, 3.694 comentários) e economia
  de modelo Sonnet/Opus (03/12, 453 curtidas, 662 comentários). Os de
  edição pura ficam entre 0 e 30 curtidas — o que puxa comentário é
  **ferramenta útil + CTA de palavra-chave**, não o efeito em si.
- **Legenda curta no vídeo, detalhe na legenda escrita** — o vídeo vende
  o gancho; a legenda entrega a lista e o CTA.
- Dois posts fora do tema (American Horror Story, 15/10/2026; meme,
  25/08/2025) — ignorados aqui.

**Adaptação para Aldo:** a cadência dele (1–2/dia) não cabe no mandato;
o que vale é o **repost no segundo horário de pico** (ex.: Reels às 18h30
e repost nos stories no dia seguinte de manhã) e o aprendizado de que
**utilidade + CTA de comentário** gera mais conversa que efeito bonito.
A skill já mede resultados a cada 7 dias; incluir "comentários por
palavra-chave" como métrica de CTA.

## 11. O que NÃO aproveitar

- O funil de vendas dele (Meta Ads + avatar + voz clonada para vender
  curso) não se aplica ao mandato e esbarra nas regras eleitorais da skill.
- Voz clonada do próprio criador: na skill do Aldo, voz sintética nunca
  imita o vereador e fala em terceira pessoa (TSE Res. 23.610/2019).
- "Comenta PALAVRA e recebe no direct" exige moderação e resposta; só
  usar se o gabinete conseguir responder — senão vira promessa vazia.
- Os números de desempenho dele (ex.: "+2,7 pontos", "11,9% mais barato",
  "417 de 417 quadros") são testes dele ou do autor da ferramenta, não
  medições nossas — citar sempre com a fonte.

---

## O que incorporar ao SKILL.md

Acréscimos concretos (aprovados pelo Aldo em 08/12/2026 e incorporados
aos arquivos indicados; o push ao repositório aguarda confirmação do
branch padrão — ver relatório de sync):

1. **Seção "Gancho Triple Hook" em `references/roteiro.md`:** contexto
   (fala + imagem + texto) → curiosidade → virada. Exigir os três canais
   no primeiro quadro do storyboard.
2. **Ritual de edição em `references/edicao.md`:** pastas
   `bruto/`, `referencia/`, `pronto/` por vídeo; storyboard numerado
   antes de renderizar; correção pelo número. (Método dele, 23/11/2026.)
3. **"Edita o meu assim" no fluxo 3B:** guardar 3–5 Reels do próprio Aldo
   como "estilo da casa" e pedir a edição a partir deles.
4. **Efeitos a pedir pelo nome, em português, um por comando**
   (`references/efeitos.md` e `references/efeitos_fala.md`): acrescentar
   órbita, parede de manchetes, mundo de interface, gancho cinético,
   barra de prompt, letra de vidro, mockup de celular, galeria, cartões
   por cima do ombro e gráfico animado — com a regra "pedido vago edita
   mal; peça o efeito pelo nome".
5. **Som pontual em `references/edicao.md`:** Openverse API (áudios livres),
   Real SFX (efeito no quadro exato) e Earshot 0.3 (gerar efeito por texto)
   como etapa de sonorização; manter a trilha gerada por código da skill.
6. **Reanimate em `references/efeitos.md`:** técnica de reconstruir animação
   em código (2–5 rodadas, Bun 1.1+, macOS/Linux), já anotada em
   `reanimate-nota.md`.
7. **Roteiro no jeito de falar:** guardar falas reais do Aldo como
   referência de tom em `perfil_criador.md`; todo roteiro novo deve soar
   como ele, sem imitá-lo com voz sintética.
8. **Economia de modelo:** Sonnet como principal + Opus como conselheiro
   (`/advisor opus`) e Haiku para tarefas pequenas — anotar como opção
   de custo no fluxo de renderização.
9. **CTA de comentário com palavra-chave** no passo 4 (legenda): "Comenta
   BAIRRO" etc., com a condição de o gabinete responder; medir
   comentários por palavra-chave no passo 6 (medir e ajustar).
10. **Repost no segundo horário de pico:** incluir no passo 5
    (publicação) a opção de republicar o Reels no dia seguinte em outro
    horário de pico, como teste A/B de horário.

---

*Levantamento feito em 08/12/2026 a pedido de Aldo. Fontes: legendas de
80 posts de @ninja.automacoes (15/08/2025–08/12/2026) e descrições
armazenadas (media-understanding) dos 75 vídeos. Arquivos brutos em
`~/workspace/instagram/ninja-automacoes/` (posts-p1.json, posts-p2.json,
todas-legendas.txt, mu-b1..b5.json, media-understanding.txt).*
