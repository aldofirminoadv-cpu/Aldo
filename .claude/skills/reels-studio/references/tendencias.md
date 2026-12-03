# Radar de tendências (Apify)

## 1. Coletar Reels dos perfis de referência
Ferramenta: `mcp__Meu_Apify__apify--instagram-reel-scraper`
```json
{
  "username": ["perfil_ref_1", "perfil_ref_2", "perfil_ref_3"],
  "resultsLimit": 25,
  "onlyPostsNewerThan": "14 days",
  "skipPinnedPosts": true,
  "waitSecs": 45
}
```
- `includeTranscript: true` traz o texto falado (útil para estudar ganchos), mas **é pago por minuto** — avise o usuário.
- `includeDownloadedVideo` é pago e **não deve ser usado para repostar**; só se o usuário quiser estudar um vídeo localmente.
- Se o run não terminar em `waitSecs`, consulte com `get-actor-run` e depois `get-dataset-items` (campos úteis:
  `url,ownerUsername,videoPlayCount,videoViewCount,likesCount,commentsCount,sharesCount,timestamp,caption,hashtags,videoDuration,musicInfo,transcript`).
- Para descobrir áudio em alta: passe a URL do áudio (`https://www.instagram.com/reels/audio/<id>/`) no campo `username`.
- Por hashtag ou palavra-chave: os atores "Instagram Hashtag Scraper" e "Instagram Search Scraper" do Apify (se estiverem habilitados na conta).

## 2. Seguidores de cada perfil (para medir viralidade real)
`mcp__Meu_Apify__apify--instagram-profile-scraper` com `path: "/"`, `query: {"username": "perfil"}` → campo `followersCount`.
Monte `seguidores.json`: `{"perfil_ref_1": 120000, ...}`.

## 3. Ranquear
Salve os itens do dataset num arquivo `.json` (lista) e rode:
```
python3 scripts/rank_trends.py reels.json --followers seguidores.json --top 15 --md tendencias.md
```
Pontuação = √(views por hora) × (1 + 8 × taxa de engajamento) × bônus de views/seguidor.
- **views/seguidor > 3x** = o algoritmo empurrou para fora da base → formato com potencial viral.
- Engajamento pondera comentários (2×) e compartilhamentos (3×), que pesam mais no alcance.

## 4. O que extrair dos vencedores (para o relatório ao usuário)
Para cada um dos 5 melhores, anote:
- **Formato**: lista/top N, antes-e-depois, mito vs verdade, tutorial rápido, POV, storytelling, reação, bastidor.
- **Gancho**: texto exato dos 2 primeiros segundos (legenda 1ª linha / transcrição) e o *tipo* (curiosidade, erro comum, número, contraste, promessa).
- **Ritmo**: duração, quantos cortes, se tem legenda na tela.
- **Áudio**: em alta (reutilizável via `audioConfiguration` do Metricool em contas Business) ou original.
- **CTA**: o que pede no final.
Depois transforme em 3–5 ideias **originais** para o nicho do usuário, com gancho já escrito.
