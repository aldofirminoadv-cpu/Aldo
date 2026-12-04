# 01 — Os 5 pilares do mandato (36 s, marca v2)

**Legenda:**
Cinco verbos, cinco cores. Cada pilar é uma ação, não só uma ideia. 💙

🤝 Cooperar — política feita junto, com a comunidade
🌳 Preservar — cidade sustentável para as próximas gerações
📚 Educar — escola de qualidade e oportunidade para a juventude
❤️ Cuidar — saúde e assistência perto de quem precisa
📍 Conectar — mandato aberto, presente nos bairros e nas redes

Qual desses é o mais urgente no seu bairro? Comenta aqui 👇

Tradição que inspira. Juventude que transforma.
#AldoBolinha #MataDeSaoJoao #Vereador #vereadordopovo

**Observações:** fotos reais (ensaio) recortadas sem fundo — é edição, não IA generativa. Para narrar com a
sua voz: grave as falas dos campos "say" em ordem e rode `scripts/narrate.py ... --audio voz.mp3`.

---
# 02 — Os 5 pilares com locutor (40,6 s)
Mesmo vídeo do 01, narrado por um locutor com voz sintética (Kokoro `pm_alex`, voz genérica, não imita
ninguém). As falas ficaram em 3ª pessoa ("o mandato do vereador Aldo Bolinha") para não parecer a voz do Aldo.
Gerar de novo: `python3 scripts/narrate.py examples/marca/02_cinco_pilares_locutor.json -o examples/marca/narrado/02_cinco_pilares_locutor_narrado.json --engine kokoro --voice pm_alex --rate +6%`
e depois `python3 scripts/explainer.py examples/marca/narrado/02_cinco_pilares_locutor_narrado.json -o examples/marca/02_cinco_pilares_locutor.mp4`.
Trilha de fundo: `python3 scripts/trilha.py -o examples/marca/narrado/trilha_animado.m4a --dur 40.6` (original, gerada por código; `"music_volume": 0.15`, abaixa sozinha quando a voz entra).
No notebook, com internet, `--engine edge` (padrão, voz pt-BR-AntonioNeural) também funciona.

**Legenda:** a mesma do 01, acrescentando no fim: "🎙️ Narração com voz gerada por IA."
**Ao publicar:** ative o rótulo "Feito com IA" do Instagram (exigência da Res. TSE 23.610/2019 para conteúdo com IA).

# 03 — Os 5 pilares com locutora (39,9 s)
Igual ao 02, com voz feminina (Kokoro `pf_dora`) e trilha de 39,9 s:
`python3 scripts/narrate.py examples/marca/02_cinco_pilares_locutor.json -o examples/marca/narrado/03_cinco_pilares_locutora_narrado.json --engine kokoro --voice pf_dora --rate +6%`
(gere a trilha com `--dur` igual à duração do vídeo, para o fim da música não ser cortado). Mesma legenda e rótulo de IA do 02.
