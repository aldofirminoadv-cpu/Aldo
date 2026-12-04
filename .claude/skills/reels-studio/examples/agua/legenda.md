# 01 — Economia de água no verão (49 s, locutora + trilha)

**Legenda:**
No verão, cada gota conta. 💧☀️

🚿 Banho de 15 min: ~135 litros. Em 5 min: ~45.
🪥 Escovar os dentes com a torneira aberta: 12 litros. Fechada: menos de 1.
🧹 Calçada na mangueira (15 min): 279 litros. Na vassoura: zero.
🚗 Carro na mangueira (30 min): 216 litros. No balde: ~40.

E mais: conserte vazamentos, reuse a água da máquina, regue cedo ou à noite e mantenha a caixa d'água tampada (ajuda contra a dengue também 🦟).

Mata de São João recebe muita gente no verão. Economizar é garantir água para todos. 💙

Qual dica você já usa? Comenta aqui 👇

Tradição que inspira. Juventude que transforma.

🎙️ Narração com voz gerada por IA.
Fonte dos números: Sabesp (dicas de economia de água).

#AldoBolinha #MataDeSaoJoao #EconomiaDeAgua #Verao #PraiaDoForte #Sustentabilidade

**Ao publicar:** ative o rótulo "Feito com IA". Capa sugerida: primeiro quadro ("No verão, cada gota conta").

**Gerar de novo:**
`python3 scripts/narrate.py examples/agua/01_economia_agua_verao.json -o examples/agua/narrado/01_economia_agua_verao_narrado.json --engine kokoro --voice pf_dora --rate +12% --pad 0.25`
`python3 scripts/trilha.py -o examples/agua/narrado/trilha.m4a --dur 49.1 --seed 3` (e `"music": "trilha.m4a"` no roteiro narrado)
`python3 scripts/explainer.py examples/agua/narrado/01_economia_agua_verao_narrado.json -o examples/agua/01_economia_agua_verao.mp4`
