# 01 — Economia de água no verão (49 s, locutora + trilha, números da Embasa)

**Legenda:**
No verão, cada gota conta. 💧☀️

🚿 Banho de 15 min com o chuveiro ligado: 144 litros. Desligue enquanto se ensaboa.
🪥 Escovar os dentes com a torneira aberta: cerca de 25 litros. Fechada: só 1.
🍽️ Louça com a torneira aberta por 15 min: 243 litros. Fechando para ensaboar: 46.

E mais: conserte vazamentos, varra a calçada em vez de lavar, use balde no carro e mantenha a caixa d'água tampada (ajuda contra a dengue também 🦟).

Mata de São João recebe muita gente no verão. Economizar é garantir água para todos. 💙

Qual dica você já usa? Comenta aqui 👇

Tradição que inspira. Juventude que transforma.

🎙️ Narração com voz gerada por IA.
Fonte dos números: Embasa.

#AldoBolinha #MataDeSaoJoao #EconomiaDeAgua #Verao #PraiaDoForte #Sustentabilidade

**Fonte:** números da Embasa publicados pelo BNews (Junho Verde e Dia Mundial da Água). Calçada e carro ficaram
sem número porque a Embasa não divulga esses dados. Confira os números no site da Embasa antes de postar.

**Ao publicar:** ative o rótulo "Feito com IA". Capa sugerida: primeiro quadro ("No verão, cada gota conta").

**Gerar de novo:**
`python3 scripts/narrate.py examples/agua/01_economia_agua_verao.json -o examples/agua/narrado/01_economia_agua_verao_narrado.json --engine kokoro --voice pf_dora --rate +12% --pad 0.25`
`python3 scripts/trilha.py -o examples/agua/narrado/trilha.m4a --dur 49.3 --seed 3` (e `"music": "trilha.m4a"` no roteiro narrado)
`python3 scripts/explainer.py examples/agua/narrado/01_economia_agua_verao_narrado.json -o examples/agua/01_economia_agua_verao.mp4`

---
# 02 — Versão curta (38 s): só economia de água, sem foto e sem pilar
Roteiro: `02_economia_agua_curto.json` (narrado: `narrado/02_economia_agua_curto_narrado.json`, trilha `trilha_curto.m4a`).

**Legenda:**
No verão, cada gota conta. 💧☀️

🚿 Banho de 15 min com o chuveiro ligado: 144 litros. Desligue enquanto se ensaboa.
🪥 Escovar os dentes com a torneira aberta: cerca de 25 litros. Fechada: só 1.
🍽️ Louça com a torneira aberta por 15 min: 243 litros. Fechando para ensaboar: 46.

E mais: conserte vazamentos, varra a calçada em vez de lavar e mantenha a caixa d'água tampada (ajuda contra a dengue também 🦟).

Qual dica você já usa? Comenta aqui 👇

🎙️ Narração com voz gerada por IA.
Fonte dos números: Embasa.

#AldoBolinha #MataDeSaoJoao #EconomiaDeAgua #Verao #Embasa #Sustentabilidade

---
# 03 — Versão colagem de papel (38 s), mesma narração e dados da 02
Estilo aprendido do anúncio de @thiagoalvesia: página de jornal, papel kraft, caderno, cartolina, letras de revista,
tesoura recortando a manchete, stop-motion e legenda em tira de papel. Roteiro: `narrado/03_economia_agua_colagem.json`
(reaproveita a voz, as palavras e a trilha da 02). Legenda do post: a mesma da 02.
