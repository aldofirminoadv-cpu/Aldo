# Catálogo de efeitos e transições (`scripts/animate.py`)

Tudo roda localmente (Pillow + numpy + ffmpeg), sem custo. Sons de impacto, tijolos, água e "whoosh" são
sintetizados automaticamente (`"sfx": true`); desligue com `"sfx": false`.

## Efeitos de cena (`"fx": [...]`)
| fx | O que faz | Bom para |
|---|---|---|
| `bricks_build` | tijolos caem e constroem uma parede atrás do texto (`build_time`, padrão 1,6 s) | "tijolo por tijolo", obras, construção do mandato |
| `waterfall` | cachoeira animada (lâmina d'água, gotas, espuma, lago com ondas); `band: [0.12, 0.88]` | meio ambiente, rios, abastecimento |
| `rain` | chuva diagonal com respingos | alerta de chuva, alagamentos |
| `confetti` | confete caindo | aprovações, vitórias, aniversários |
| `shine` | brilho que passa por cima do texto | frase-tese, slogan, fechamento |
| `shake` | tremor de câmera no início da cena + som de impacto | "URGENTE", revelação |

## Transições de entrada (`"transition"`)
| transition | Duração padrão | Descrição |
|---|---|---|
| `wall_break` | 1,3 s | parede despenca, racha e explode em tijolos 3D revelando a próxima cena |
| `water` | 1,2 s | a tela enche de água e escoa revelando a nova cena |
| `slide` | 0,45 s | troca vertical estilo feed |
| `zoom` | 0,5 s | avanço de câmera |
| `glitch` | 0,4 s | falha digital (RGB + fatias) |
| `flash` | 0,35 s | flash branco |
| `fade` | 0,4 s | dissolve |
Ajuste com `"transition_duration"`.

## Animações de texto (`"anim"`)
`words` (palavra a palavra), `pop`, `slide_up`, `typewriter`, `zoom`, `list` (itens separados por `|`),
`3d` (texto gira no eixo horizontal com perspectiva), `counter` (número contando: texto com `{n}` +
`"counter": {"from": 0, "to": 150, "prefix": "R$ ", "suffix": " mil", "decimals": 0}`).
Texto em relevo 3D: `"text_depth": 8` no roteiro (ou `"depth"` por cena).

## Efeitos para pedir pelo nome (em português, um por comando)
Peça cada efeito pelo nome, em português, um por comando ("põe zoom que atravessa no segundo 3", "põe parede de manchetes na cena 2"). Pedido vago ("edita esse vídeo") edita mal — segundo o @ninja.automacoes, é o motivo mais comum de o agente "editar mal". Ritmo: um efeito grande a cada 2–3 cenas, transições rápidas nas demais.

| Efeito (pedir pelo nome) | O que faz | Onde já existe na skill |
|---|---|---|
| órbita | a câmera gira ao redor do assunto | novo — compor com `zoom` + pan |
| parede de manchetes | grade de manchetes/prints atrás da fala | prints de manchete no `explainer.py` |
| mundo de interface | o vídeo vira tela de app | seção "Estilo tela de app" em `references/explainer.md` |
| gancho cinético | texto em movimento no gancho | `anim: words` / `zoom` no gancho |
| barra de prompt | barra de pedido sendo digitada | `barra_prompt` em `references/efeitos_fala.md` |
| letra de vidro | palavra grande com efeito de vidro | `cartoes` (estilo vidro) / `legenda_gigante` em `efeitos_fala.md` |
| mockup de celular | o vídeo aparece dentro de um celular | vídeo dentro do celular no `explainer.py` |
| galeria | grade de fotos/vídeos entrando em sequência | novo — compor com `media` + `overlay` |
| cartões por cima do ombro | cartões de número sobre os ombros | `cartoes` em `efeitos_fala.md` |
| gráfico animado | gráfico crescendo ao lado da fala | `tela_dividida` em `efeitos_fala.md` |

## Fotos, vídeos e recortes
- `"media": "foto.jpg"` → fundo com zoom lento (Ken Burns) e escurecimento (`media_dim`).
- `"media": "trecho.mp4"` → vídeo de fundo (cortado para 9:16 automaticamente).
- `"overlay": {"path": "aldo_recortado.png", "pos": [0.5, 0.78], "scale": 0.6}` → PNG sem fundo que entra com "pop".
  Para recortar a pessoa da foto: Adobe `image_remove_background` (após `adobe_mandatory_init`) ou Picsart.

## Receitas
- **Problema → solução:** cena 1 com foto do problema (`media`), cena 2 `wall_break` + `3d` "RESOLVIDO".
- **Prestação de contas:** `bricks_build` + `counter` + `confetti`.
- **Alerta de chuva:** `rain` + `shake` no gancho, `water` na virada.
- **Slogan final:** `3d` + `shine` + `handle`.

## Efeitos fotorrealistas com IA (opcional, pagos)
Quando o usuário quiser cachoeira/parede real filmada, cenas 3D realistas ou B-roll gerado:
- Figma Weave (`weave_find_model` → `weave_run_model`) para gerar clipes de vídeo/imagem com modelos generativos;
- Adobe (`animate_design`, `video_create_quick_cut`, Firefly) e Picsart (`picsart_scene_*`, export) para motion e montagem.
Sempre: avisar o custo antes, nunca gerar rosto/voz de pessoa real, marcar como conteúdo de IA. Use o clipe gerado
como `media` de uma cena e aplique as transições locais por cima.

## Reanimate — reconstruir animação em código
Skill gratuita e de código aberto (MIT) para o Claude Code (técnica do @ninja.automacoes, vídeo 02/12/2026): reconstrói uma animação em código, grava a própria cópia e compara com o original, em geral de duas a cinco rodadas. No teste do próprio autor, na Vercel Toolbar, 417 de 417 quadros saíram idênticos. Funciona com site no ar, gravação de tela, MP4, GIF ou Lottie; pede Bun 1.1 ou mais novo, no macOS ou Linux. **Usar só em sites próprios ou com permissão** — fontes, imagens e código de outros sites continuam sendo dos donos deles.
Uso prático: refazer animações de referência (ex.: estilo "tela de app", colagem, explicativo animado) com os textos, cores e imagens do mandato, sem copiar o conteúdo de terceiros. Anotação original: `reanimate-nota.md`.

## Efeitos do vídeo de referência (Anderson Sá, 08/12/2026)
Estilo documentado em `references/estilo-video-referencia.md` (vídeo em
`referencia/video-anderson-sa-08-12.mp4`, material interno — não vai para o repo).

| Efeito (pedir pelo nome) | O que faz | Onde está |
|---|---|---|
| checklist animada | cartão escuro com itens marcados um a um, contador `NN/TT` e rodapé | `draw_checklist` em `animate.py` (cena com `"checklist": {...}`); receita em `estilo-video-referencia.md` §6 |
| cartão de foto empilhado | duas fotos com borda branca, levemente rotacionadas e sobrepostas | receita em `estilo-video-referencia.md` §4 (Pillow: cartão + `rotate(±2)`) |
| bolha de comentário | retângulo branco com avatar azul e `@handle`, CTA de seguir | receita em `estilo-video-referencia.md` §7 |
| caixa de pergunta | pílula branca com avatar, `você • agora` e pergunta, CTA de comentário | receita em `estilo-video-referencia.md` §8 |

O chip de logo `aldo.bolinha` (fixo no canto superior esquerdo) e o título cinético
gigante do gancho também estão documentados no mesmo arquivo (§1 e §2).
