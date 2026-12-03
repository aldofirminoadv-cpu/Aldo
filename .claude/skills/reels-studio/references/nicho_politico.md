# Nicho político — vereador

## O que os perfis de referência mostram (coleta de 03/12/2026, últimos 12 posts)
| Perfil | Seguidores | O que mais performa | Padrões |
|---|---|---|---|
| @nikolasferreiradm | 26,1 mi | vídeos falando direto para a câmera, 1–3 min (0,8–3,5 mi curtidas) | frase-tese curta como legenda ("Você paga, o Senado ganha!", "Plantou, colheu"); "Vitória!!! Barramos…"; resumo semanal ("Resumão do Brasil"); conflito claro e linguagem simples |
| @andrejanones | 10,3 mi | vídeos "🚨 URGENTE!" (500–700 mil curtidas, até 170 mil comentários) | senso de urgência, pedido explícito de ajuda ("me ajudem a denunciar/compartilhar"), anúncio de live, bastidores do dia a dia |
| @lulaoficial | 21 mi | vídeo curto humanizado de 14 s (409 mil curtidas) > vídeos institucionais longos | retrospectiva do ano, história pessoal, entrega concreta do governo, carrosséis informativos |

**Tradução para um mandato municipal:**
1. **Tese em uma frase** no gancho e na legenda ("Rua sem calçamento não é destino, é descaso").
2. **Vitória concreta** com número/lugar: "Aprovado! A indicação do WhatsApp no SAMU…".
3. **Urgência local** (com fato verificável): "🚨 Atenção, moradores do Litoral…".
4. **Humanização**: bastidores, família, comunidade, caminhadas nos bairros (é o que mais engaja no @aldobolinha).
5. **Resumo semanal** "Resumão da Câmara" — 30–45 s com 3 pautas.
6. **Chamada para comentar** com demanda do bairro → vira pauta → vira novo vídeo (ciclo de engajamento).

## Pilares de conteúdo sugeridos (semana tipo)
| Dia | Formato | Efeito sugerido (`animate.py`/`edit_video.py`) |
|---|---|---|
| Seg | Resumão da Câmara (corte da sessão + legendas) | `edit_video.py` + gancho + `slide` entre pautas |
| Ter | Bairro em foco (vídeo na rua, problema → cobrança) | vídeo real + `wall_break` na virada "problema → solução" |
| Qua | Explicando direito (advogado): "Você sabia que…" | `animate.py` com `3d`, `list`, `shine` |
| Qui | Vitória/entrega com número | `counter` + `confetti` + `bricks_build` ("tijolo por tijolo") |
| Sex | Bastidor/humano (família, juventude, eventos) | vídeo real, música, cortes rápidos |
| Sáb | Utilidade pública (chuva, lixo, dengue, vacinação) | `rain`, `water`, `waterfall` |
| Dom | Pergunta para a comunidade (caixinha/enquete) | animação curta + CTA de comentário |

## Ganchos prontos (adapte com fatos reais)
- "🚨 Atenção, [bairro]: isso muda a sua rua."
- "Me perguntaram por que [problema]. A resposta é simples."
- "Aprovado! [conquista] em Mata de São João."
- "Você paga imposto. Você tem direito a [serviço]."
- "3 coisas que a Câmara votou essa semana (e que mexem com você)."
- "Fui até [local] ver de perto. Olha isso."
- "Isso aqui não pode ser normal." (problema real + cobrança)

## Regras obrigatórias (política + lei)
Não é aconselhamento jurídico — em caso de dúvida, consultar a assessoria jurídica do mandato.
1. **Fatos verificáveis apenas.** Números, datas, valores e nomes de projetos sempre conferidos com o usuário ou com fonte oficial (site da Câmara/Prefeitura, ata, Diário Oficial). Nunca inventar conquista.
2. **Nada de deepfake ou montagem enganosa.** Não criar/alterar voz, rosto ou fala de qualquer pessoa (adversários, aliados ou o próprio vereador) para parecer real. A Resolução TSE 23.610/2019 (atualizada em 2024) proíbe deepfake em propaganda eleitoral e exige rótulo para conteúdo feito com IA — aplique o rótulo sempre (`isAiGenerated: true`) e escreva "Conteúdo produzido com IA" na legenda quando houver imagem/vídeo sintético.
3. **Fora do período eleitoral, sem pedido explícito de voto** (Lei 9.504/97, art. 36-A permite divulgar atuação parlamentar e posicionamentos, mas não pedir voto antes da campanha). Prestar contas do mandato é permitido.
4. **Perfil pessoal ≠ comunicação oficial.** Não usar servidores, equipamentos ou verba da Câmara para produzir conteúdo pessoal; brasão/identidade oficial só onde a regra local permitir (CF art. 37, §1º veda promoção pessoal na publicidade institucional).
5. **Críticas a adversários:** só com fato público e fonte; sem ofensa pessoal, sem expor dados de terceiros.
6. **Imagens de pessoas** (crianças principalmente): só com autorização; nada de expor vulneráveis.
7. **Urgência com responsabilidade:** "🚨 URGENTE" só para fato real e atual (chuva forte, interdição, prazo).

## Descobrir mais referências (inclusive editores de vídeo)
- `apify--instagram-profile-scraper` devolve `relatedProfiles` de cada perfil → use para achar vereadores, prefeitos e criadores de edição parecidos.
- Rode o radar (`references/tendencias.md`) também com perfis de **edição/motion** que o usuário indicar e com vereadores de cidades do mesmo porte — eles são o comparativo realista para um perfil de 5 mil seguidores.
- Compare sempre por **views/seguidor** e não por números absolutos (perfis nacionais têm milhões).
