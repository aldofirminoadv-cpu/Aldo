# Publicação e agendamento

## 1. Hospedar o arquivo (URL pública)
O Metricool só aceita URLs públicas (ou Google Drive/Dropbox vinculados à conta Metricool).
- Picsart: `picsart_upload_local_files` (de um shell) ou `picsart_drive_upload_ask` → use a `url` retornada.
- Google Drive: `mcp__Google_Drive__create_file` e compartilhar o link, se o Drive estiver vinculado ao Metricool.
Nunca publique o arquivo num host público sem o usuário saber.

## 2. Melhor horário
`getBrandSettings` → `blogId`, `timezone`.
`getBestTimeToPostByNetwork` (instagram/tiktok/youtube) para os próximos 7 dias → escolha os 2–3 maiores valores, sem repetir dia.

## 3. Resumo para aprovação (sempre antes do primeiro agendamento)
```
🎬 reel_01.mp4 (22 s) — capa: quadro 0,8 s
📝 Legenda: ...
#️⃣ #a #b #c
📅 Instagram Reel + TikTok — qui 05/12 às 19:00 (America/Sao_Paulo)
Confirma?
```

## 4. Chamada `createScheduledPost`
`info` (string JSON):
```json
{
  "autoPublish": true,
  "draft": false,
  "text": "Primeira linha com o gancho\n\nCorpo...\n\n#tag1 #tag2",
  "firstCommentText": "",
  "media": ["https://URL-PUBLICA/reel.mp4"],
  "videoCoverMilliseconds": 800,
  "providers": [{"network": "instagram"}, {"network": "tiktok"}],
  "publicationDate": {"dateTime": "2026-12-05T19:00:00", "timezone": "America/Sao_Paulo"},
  "shortener": false,
  "smartLinkData": {"ids": []},
  "instagramData": {"type": "REEL", "showReelOnFeed": true, "isAiGenerated": true},
  "tiktokData": {"privacyOption": "PUBLIC_TO_EVERYONE", "isAigc": true, "title": ""}
}
```
- `isAiGenerated`/`isAigc`: `true` para vídeos animados/gerados por IA; `false` para vídeo real do usuário só com cortes e legendas.
- `type: "TRIAL_REEL"` → mostra só para não seguidores primeiro: ótimo para testar ganchos sem afetar o perfil.
- Áudio em alta (conta Business ligada a página do Facebook): `"audioConfiguration": {"audioId": "nome da música ou id", "audioVolume": 30, "videoVolume": 100}`.
- YouTube Shorts: provider `youtube` + `"youtubeData": {"title": "...", "type": "short", "privacy": "public", "madeForKids": false}`.
- Facebook Reel: provider `facebook` + `"facebookData": {"type": "REEL"}`.
- Devolva os `plannerUrl` ao usuário.

## 5. Modo piloto automático
Só quando o usuário pedir com todas as letras (ex.: "pode publicar sem me perguntar"). Mesmo assim:
- limite de no máximo 1–2 posts por dia por rede;
- nada de temas sensíveis, promessas, preços ou menções a terceiros sem revisão;
- envie o resumo de tudo que foi agendado logo em seguida;
- se houver qualquer dúvida sobre o conteúdo, agende como `draft: true` e avise.

## Alternativa sem Metricool
`picsart_social_post_preview` com `media` (URL do Picsart), `caption`, `platforms` e `scheduledFor` — abre a prévia; o usuário clica em Postar/Agendar. Acompanhe com `picsart_social_post_status`.
