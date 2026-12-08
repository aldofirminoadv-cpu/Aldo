# Efeitos sobre vídeo de fala (`scripts/efeitos_fala.py`)

Para quando o vereador **grava ele mesmo falando** para a câmera. O script recorta a pessoa do fundo
(IA local, `rembg`), quadro a quadro, e com isso dá para pôr texto **atrás da cabeça**, deixar a cabeça **sair da
moldura**, desenhar um **contorno rabiscado** em volta dela etc. Referência de técnica: vídeos de efeitos do
@ninja.automacoes (dez/2026): só a técnica é copiada, nunca o conteúdo.

```
pip install "rembg[cpu]"        # uma vez; baixa o modelo u2net_human_seg (176 MB) no 1º uso
python3 scripts/efeitos_fala.py efeitos.json -o x --contact-sheet folha.png    # confira 1 quadro por efeito
python3 scripts/efeitos_fala.py efeitos.json -o x --preview-frame 2.5 q.png
python3 scripts/efeitos_fala.py efeitos.json -o reel.mp4
```
- Saída 1080×1920, 30 fps, áudio original preservado (corte com `inicio`/`fim`).
- O recorte é calculado só nos trechos que precisam dele, a 10 máscaras/s (interpoladas), e fica em cache
  (`~/.cache/reels-studio/mascaras`). Custo: ~0,25 s por máscara (u2net_human_seg) ou ~0,12 s (`--mask-model u2netp`,
  mais rápido e menos preciso). 30 s de efeitos com recorte ≈ 75 s de processamento.
- Fundo liso e boa luz deixam o recorte melhor. Plano médio ou close (cabeça no terço de cima) funciona melhor.

## JSON
Modelo para copiar: `examples/fala/01_modelo_fala.json` (troque `video`, `srt`, textos e tempos; valores de cartões e gráficos só com dado oficial).
```json
{
  "video": "fala.mp4",
  "inicio": 0.4, "fim": 32,
  "theme": "aldo",
  "efeitos": [
    {"tipo": "texto_atras", "t": [0, 2.2], "texto": "SAÚDE"},
    {"tipo": "zoom", "t": [2.2, 3.4], "escala": 1.25},
    {"tipo": "cartoes", "t": [6, 9], "itens": [{"valor": "1.204", "rotulo": "atendimentos"}]}
  ],
  "legendas": {"srt": "legendas.srt", "destaques": ["saúde", "posto"], "estilo": "contorno"}
}
```
`t` = [início, fim] em segundos do trecho já cortado. Vários efeitos podem ficar ativos juntos; a ordem de
camadas é automática (capa → texto atrás/holofote/rabisco → layouts → cartões/selo → zoom/tremida → cinema →
flash → barra/legenda gigante/rótulo/lista → legendas).
`"theme": "aldo"` usa a fonte Poppins e as cores da marca; `"cores": {"accent": "#0055FF"}` troca cores pontuais.

## Catálogo
| tipo | parâmetros | o que faz |
|---|---|---|
| `texto_atras` | `texto`, `y` (0,24), `tamanho`, `largura`, `cor`, `fonte` (`head`/`serif`), `sombra` | palavra gigante entre o fundo e a pessoa ("matéria de capa") |
| `capa_revista` | `palavra`, `cabecalho`, `edicao`, `data`, `chamada`, `cor_chamada`, `codigo_barras` | vídeo P&B, cabeçalho de revista com filetes, palavra serifada gigante atrás da cabeça, chamada e código de barras |
| `holofote` | `texto`, `y`, `cor` (`dourado`), `tamanho`, `atras` (true) | escurece com vinheta funda, cone de luz de cima, texto dourado com brilho (atrás da pessoa) |
| `rabisco` | `cor`, `distancia` (5) | contorno branco desenhado à mão em volta da pessoa, tremendo a 12 qps |
| `quebra_moldura` | `titulo`, `escala` (0,78), `topo` (0,34), `corte_topo` (auto), `fundo` | vídeo num cartão sobre fundo pontilhado e a cabeça "saindo" por cima da moldura |
| `tela_dividida` | `titulo`, `dados` [[rótulo, valor]], `formato` ("{} mil"), `foco` (0,5) | em cima título + gráfico de barras crescendo; embaixo o vídeo num cartão |
| `pip` | `titulo`, `escala` (0,62), `x`, `y`, `fundo` | fundo escuro quadriculado e o vídeo num cartão vertical flutuando |
| `cartoes` | `itens` [{`valor`, `rotulo`, `cor`}], `estilo` (`vidro`/`solido`), `posicoes` [[x,y]] | cartões de número sobre os ombros, entrando em sequência (vidro = desfoque + véu branco + borda fina) |
| `zoom` | `escala` (1,25), `modo` (`soco`/`atravessa`), `cx`, `cy` | zoom seco no rosto (centro automático pela cabeça) ou zoom que atravessa a tela e termina em flash |
| `tremer` | `forca` (26) | tremida de impacto que vai sumindo |
| `cinema` | `tarjas` (0,13), `texto` | cor de cinema (sombras azul-petróleo, pele quente) + tarjas pretas entrando |
| `flash` | `cor` | clarão curto para corte de impacto (use 0,15–0,25 s) |
| `barra_prompt` | `texto`, `y` (0,8), `digitar` (1,6 s), `placeholder` | barra de pedido digitando a frase, botão de enviar pulsando no fim |
| `legenda_gigante` | `pequeno`, `grande`, `y` (0,7), `fonte` (`serif`), `caixa` | caixa clara: palavra pequena azul + palavra GIGANTE serifada |
| `rotulo` | `texto` ("01  ÓRBITA"), `y`, `cor` (#FBBF24) | etiqueta numerada no canto — vídeos de lista ou antes × depois |
| `lista` | `titulo` ("NESTE VÍDEO"), `itens[]`, `marcar_em[]` (segundos), `y` | lista lateral em vidro escuro, marcando e riscando cada item |
| `selo` | `texto` ("FICA"), `cor`, `giro`, `x`, `y`, `tamanho` | carimbo que cai com batida |

### Pedir o efeito pelo nome
Peça cada efeito pelo nome, em português, um por comando ("põe legenda gigante", "põe zoom que atravessa no segundo 3"). Pedido vago ("edita esse vídeo") edita mal — é o motivo mais comum de o agente errar o corte. Nomes que já existem neste catálogo: `zoom` (soco / que atravessa), `barra_prompt`, `legenda_gigante`, `cartoes` (cartões de vidro por cima do ombro), `tela_dividida` (gráfico animado), `capa_revista` (mockup/capa de revista). Nomes novos, a pedir pelo nome e compor com os efeitos acima: **órbita** (a câmera gira ao redor da pessoa), **parede de manchetes** (manchetes em grade atrás da fala), **mundo de interface** (o vídeo vira tela de app), **gancho cinético** (texto em movimento no gancho) e **galeria** (grade de fotos/vídeos que entram em sequência).

### Legendas
- `legendas.srt`: blocos de 2–5 palavras (ver `references/edicao.md`). As palavras de cada bloco acendem em sequência.
- `legendas.words`: o `*_palavras.json` do `narrate.py` (tempos exatos).
- `destaques`: palavras sempre coloridas (`cores_destaque`, padrão azul da marca e amarelo).
- `estilo`: `contorno` (branco com borda preta, padrão) ou `claro` (texto preto numa caixa branca, estilo app).
- `tamanho` (72), `y` (0,72), `maiusculas` (true).

## Receitas (vídeo de 30–45 s do vereador falando)
1. **Gancho 0–2 s:** `texto_atras` com a palavra do tema (SAÚDE, ÁGUA, ESCOLA) + `zoom` soco em 1,2 s.
2. **Contexto:** `cartoes` com 1–2 números reais (com a fonte dita na fala ou em `rotulo`).
3. **Virada no meio:** `quebra_moldura` ou `pip` com `titulo` (muda o visual, segura a retenção).
4. **Prova:** `tela_dividida` com o gráfico do dado oficial.
5. **Frase forte:** `holofote` ou `legenda_gigante` com a palavra-chave.
6. **CTA:** `barra_prompt` digitando "Comenta BAIRRO" ou `selo` "FICA" + legenda com destaques.
Ritmo: um efeito novo a cada 2–4 s; nunca mais de 2 efeitos "grandes" (capa, holofote, moldura) seguidos;
`flash` ou `zoom` de 0,2 s nos cortes. `capa_revista` funciona como capa/thumbnail (use no 1º segundo).

## Regras
- Use só vídeos **gravados pelo próprio vereador** (ou com autorização de quem aparece). Nada de rosto sintético.
- Números nos cartões/gráficos só com fonte oficial; diga a fonte na fala ou na legenda.
- Marque o post como conteúdo editado com IA quando houver recorte/efeitos que alterem a cena de forma relevante.
- Fotos e vídeos com o rosto do vereador ficam fora do repositório público (`marca/videos/` está no `.gitignore`).
