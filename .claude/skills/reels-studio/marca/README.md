# Identidade visual — Aldo Bolinha (marca v2)

Use estes arquivos em todo vídeo, capa e arte do mandato. No roteiro do `explainer.py`, aponte para eles com o
prefixo `marca:` (ex.: `"src": "marca:fotos/recortes/aldo_camiseta-preta_acenando_horizontal.png"`) e use
`"theme": "aldo"` para cores e fonte. Novas fotos: `python3 scripts/cutout.py foto.jpg --nome roupa_pose` e
adicione uma linha no catálogo abaixo.

## Cores
| Nome no tema | Hex | Uso |
|---|---|---|
| `marinho` (= `bg`, `ink`) | #0A477D | fundo principal, texto sobre cores claras |
| `azul` | #0974E6 | círculo "bolinha", fundos de destaque |
| `ciano` | #31CEFB | "L" do logo, detalhes |
| `turquesa` | #00A9AE | "D" do logo |
| `verde` (= `accent`) | #B2D24B | ponto do logo, marca-texto, destaque |
| `claro` | #F2F7FB | fundo claro das artes |
Regra: uma cor de destaque por tela (verde sobre marinho/azul; marinho sobre verde/ciano). Vermelho (`alert`) só para alerta/boato.

## Tipografia
Poppins (OFL, em `fontes/`): Black/ExtraBold nos títulos, SemiBold/Regular no corpo. Títulos curtos, primeira
palavra pesada ("**Os 5 pilares** do mandato").

## Slogans
- "Tradição que inspira. Juventude que transforma." (oficial da marca)
- "Perto das pessoas, perto de você." (bio)

## Logos (`logos/`)
| Arquivo | Uso |
|---|---|
| `logo-horizontal.png` | logo + slogan em fundo branco, 16:9 — final de vídeo, capa horizontal |
| `logo-quadrado-com-slogan.png` | logo empilhado + slogan, fundo claro — tela final 9:16, post |
| `logo-quadrado-sem-margem.png` | só o bloco A-L-D-bolinha, sem margem — figurinha/selo (A sai branco: use sobre fundo escuro) |
| `logo-perfil-azul.png` | "aldo. bolinha" branco sobre azul — avatar, assinatura, card de publicação |
| `logo-v2-horizontal-com-slogan.png`, `logo-v2-quadrado-com-slogan.png` | versões do manual (com "BOLINHA" em caixa alta) |

## Pilares do mandato (`pilares/`)
| # | Verbo (arte) | Nome (manual) | Cor | Frase oficial | Ícone |
|---|---|---|---|---|---|
| 1 | Cooperar | Cooperação | verde #B2D24B | Política feita junto, com a comunidade. | `pilar-1-cooperacao.png` (aperto de mão) |
| 2 | Preservar | Sustentabilidade | turquesa #00A9AE | Cidade sustentável para as próximas gerações. | `pilar-2-sustentabilidade.png` (árvore) |
| 3 | Educar | Educação | ciano #31CEFB | Escola de qualidade e oportunidade para a juventude. | `pilar-3-educacao.png` (livro) |
| 4 | Cuidar | Compromisso | azul #0974E6 | Saúde e assistência perto de quem precisa. | `pilar-4-compromisso.png` (coração) |
| 5 | Conectar | Conexão | marinho #0A477D | Mandato aberto, presente nos bairros e nas redes. | `pilar-5-conexao.png` (mapa de Mata de São João) |
Também: `pilares-do-mandato.png` (arte 16:9 com os 5) e `pilares-icones-com-nomes.png` (faixa do manual).
Use o pilar como "selo" do tema de cada vídeo (ex.: vídeo de saúde → ícone do coração + cor azul).

## Fotos (`fotos/originais` = foto inteira · `fotos/recortes` = sem fundo, PNG)
Ensaio em estúdio, fundo cinza. Nome = roupa_pose.
| Arquivo (mesmo nome nas duas pastas) | Pose / expressão | Bom para |
|---|---|---|
| `aldo_polo-preta_maos-juntas_vertical` | polo preta, mãos juntas à frente, sorrindo, olhando de lado | "vamos juntos", cooperação, abertura |
| `aldo_polo-branca_close-frontal` | close, polo branca, sorriso aberto olhando para a câmera | avatar, card de publicação, CTA, gancho "eu" |
| `aldo_polo-branca_close-lateral` | close, polo branca, sorrindo olhando para a esquerda do quadro | olhar apontando para um gráfico/texto à esquerda |
| `aldo_camiseta-preta_braco-estendido_horizontal` | camiseta preta, braço estendido para a direita | "olha isso", apresentar algo à direita |
| `aldo_camiseta-preta_acenando_horizontal` | camiseta preta, mão levantada acenando | abertura "oi", despedida, "segue" |
| `aldo_camiseta-preta_maos-juntas_horizontal` | camiseta preta, mãos juntas, olhando para a direita | explicando, conversa |
| `aldo_camiseta-branca_maos-no-bolso_1` / `_2` | corpo inteiro, camiseta branca, mãos no bolso, sorrindo para a câmera | apresentação, tela final, comparação lado a lado |

Regras: fotos reais do vereador só em conteúdo dele; nunca gerar rosto/voz sintéticos dele (Res. TSE 23.610/2019).
Recorte é edição (não é IA generativa), mas se usar fundo gerado por IA, marque o post como IA.

## Manual
`manual/manual-marca-aldo-v2.pdf` (3 páginas: logo horizontal, logo quadrado, os 5 pilares).
