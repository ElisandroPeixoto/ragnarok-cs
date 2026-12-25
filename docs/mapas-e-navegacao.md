# Mapas e navegação

**Teste em andamento:** o seed troca todos os mapas do jogo pelo Training Grounds, desenhado a partir dos arquivos do cliente por `tools/render_ro_map.py --no-water`: `training_grounds` (chegada, `new_1-2_evt`), `training_grounds_1f` (`iz_ac01`) e `training_grounds_2f` (`iz_ac02`), ligados por portais nessa ordem. Imagens em `assets/maps/`, palco e tiles em `backend/core/maps_data/`. Sem monstros. As seções abaixo descrevem os mapas originais; para voltar a eles, reverta os commits do teste e rode o seed.

## Rotas de mapa

O frontend tem uma única rota `/map/:mapId` (React Router); qualquer mapa do banco funciona sem reiniciar nada, e o backend não precisa estar no ar na hora de carregar o app. A navegação usa `useNavigate()`; ao voltar de uma batalha o app vai para `/map/<mapa da caçada>`.

## Tela de mapa: `frontend/src/pages/MapPage.tsx`

A rota `/map/:mapId` é única (não há mais uma rota por mapa): `MapPage` lê o `mapId` da URL, busca `GET /api/v1/maps/{id}` e mostra "Map not found" se não existir. Sem personagem selecionado, `RequireCharacter` redireciona para a seleção.

- **Mapa da cidade** (`components/TownMap.tsx`): imagem 4:3 (`maps.town_image`) com os marcadores de `map_places`; o mapa abre em 2× centrado no personagem (também o botão de reset); zoom de 1× a 3× com a roda, os botões +/− e o gesto de pinça, e arrastar para mover (matemática pura em `lib/zoom.ts`; os rótulos mantêm o tamanho). Os rótulos começam **escondidos**; **View Places** mostra e eles se escondem sozinhos depois de 5 segundos.
- **Lugares** (`lib/places.ts`): `area` (só um rótulo no mapa), `building` (rota instantânea) e `exit` (rota com seta). `buildRoutes` ordena saídas, prédios e conexões sem marcador.
- **Viagem**: não há espera. O personagem anda até a saída e, ao chegar, o cliente chama `POST /characters/{id}/travel`; o servidor valida a rota, move o personagem e a tela do mapa novo abre. Outra ordem no meio do caminho cancela a ida.
- **NPCs**: `role = "vendor"` mostra **Buy** (apagado) e **Sell** (`dialogs/TradeDialog.tsx`: arraste ou toque nos itens para a venda; o total vem do servidor em `inventory/sell`). `role = "sailor"` abre o `dialogs/PortDialog.tsx` com os destinos e tarifas de `GET /ports`.
- **Monsters nearby** (coluna da direita) e **Hunt** (no mapa): uma linha por monstro (nome, `spawn_rate` e um ícone **Details**, que abre o `MonsterDetailsDialog` com nível, EXP base, comportamento, HP, AP base, ataque, defesa, acerto, esquiva etc.) e o botão Hunt, que chama `POST /battles/` e navega para `/battle/{id}`. Ao voltar da batalha o mapa abre o pop up de resultado.
- **Zonas**: só `safe` mostra rótulo ("Safe Zone"); as outras ficam só no banco.

## Caminhar no mapa

Nos mapas com imagem, o personagem anda por **tiles** isométricos, como no tabuleiro de batalha (tiles de 48×24 num palco de 1200×900 sobre a imagem; oito direções, com diagonais (sem cortar canto bloqueado); menor caminho na tela, em velocidade constante. O combate continua com quatro).

- Clique num tile livre para andar até ele. Só o tile apontado pelo mouse fica marcado (a grade e o caminho não aparecem); no toque, o primeiro toque marca e o segundo anda.
- Andar até o tile de uma saída faz a viagem (ou entra no prédio). A seta em "Routes" e o rótulo da saída fazem o mesmo.
- Clicar num NPC leva o personagem até o lado dele e abre o que ele oferece (vender, navegar).
- A câmera acompanha o personagem enquanto ele anda. Arrastar o mapa solta a câmera até o próximo comando de andar.
- **Portais**: cada saída para outro mapa (inclusive a porta da Novice Academy) tem um portal animado (`components/WarpPortal.tsx`, `assets/effects/warp_portal/`). Clicar nele leva o personagem até lá e, ao chegar, ao outro mapa.
- **Monstros no mapa** (`components/MapMonsters.tsx`): 10, divididos entre os monstros da região conforme a chance de aparecer. Nascem em tiles aleatórios e passeiam (os de IA `passive`, como a Pupa, ficam parados). São só enfeite: quem é enfrentado continua sendo sorteado pelo servidor no **Hunt**, botão ao lado do Sit. À direita, "Monsters nearby" lista nome, percentual e detalhes.
- Andar levanta o personagem sentado. O botão **Sit**/**Stand** fica no canto inferior direito do mapa.
- A posição dentro do mapa é só visual e fica no navegador (`localStorage` `rcs_map_pos_<id>`); o servidor guarda apenas o mapa. Ao chegar num mapa, o personagem aparece na saída que leva de volta ao anterior.
- Prédios (Novice Academy) não têm imagem de mapa e continuam sem caminhada.

**Onde se anda:** `backend/core/map_grid.py` tem, para cada mapa, os polígonos caminháveis, os obstáculos, o ponto de chegada e o lugar de cada NPC. Um mapa novo ou com imagem redesenhada precisa da sua entrada ali (sem ela, não há caminhada). A API manda o resultado em `grid` (`GET /maps/{id}`). No cliente: `components/MapWalkLayer.tsx` (desenho), `components/useWalker.ts` (caminhada) e `lib/tileWalk.ts` (caminhos).

## Mapas existentes (seed)

| id | Nome | Nível | Zona | Lugares | NPCs | Monstros (peso) | Conecta com |
|---|---|---|---|---|---|---|---|
| `academy_port` | Academy Port | 1 - 10 | `safe` | Port (área); Academy Square (saída, Northeast) | Sailor (Port) | nenhum | `academy_square` |
| `academy_square` | Academy Square | 1 - 10 | `safe` | Novice Academy (saída, "Building", instantânea, para `academy`); Academy Port (Southwest); Training Field 1 (North); Academy Lighthouse (East) | Hostess (sem área) | nenhum | `academy_port`, `training_field_1`, `academy_lighthouse`, `academy` |
| `academy_lighthouse` | Academy Lighthouse | 1 - 10 | `safe` | Lighthouse (área); Academy Square (saída, West) | nenhum | nenhum | `academy_square` |
| `training_field_1` | Training Field 1 | 1 - 10 | `hostile_passive` | Training Grounds (área); Academy Square (saída, Southeast); Training Field 2 (saída, Northeast, para `training_field_2`) | Trainer (Training Grounds) | Poring (40), Pupa (10), Lunatic (30), Fabre (20) | `academy_square`, `training_field_2` |
| `training_field_2` | Training Field 2 | 1 - 10 | `hostile_passive` | Training Grounds (área); Training Field 1 (saída, Southwest); Training Field 3 (saída, Southeast, para `training_field_3`) | nenhum | Poring (40), Lunatic (40), Wilow (20) | `training_field_1`, `training_field_3` |
| `training_field_3` | Training Field 3 | 1 - 10 | `hostile_passive` | Training Grounds (área); Training Field 2 (saída, Northwest, para `training_field_2`) | nenhum | Wilow (40), Picky (40), Fabre (20) | `training_field_2` |
| `academy` | Novice Academy | (vazio) | `safe` | nenhum | nenhum (por enquanto) | nenhum | `academy_square` |

Todo personagem novo começa em `academy_port`. Mapas que saem do `MAPS` (como o antigo `novice_academy`) são apagados pelo seed e quem estava neles volta para `academy_port`. Sempre que o personagem muda de mapa pela seta de uma rota, `PATCH /api/v1/characters/{id}/place` grava o novo `current_map` e `current_map_id`, e o personagem da sessão é atualizado com a resposta. Assim o botão **Enter** do perfil leva ao último mapa visitado. Se a chamada falhar, a navegação não acontece.

## Telas internas (prédios)

Um mapa com `parent` (prédio, como a Novice Academy) não mostra o mapa da cidade: a coluna da esquerda (`INDOOR_LEFT_WIDTH` = 340) tem só o `title_card` (com o nome do mapa de fora) e `indoor_picture`, um card com a imagem do mapa (`town_image`, em `maps/places/`) como **ícone do lugar**. O conteúdo fica com os NPCs: "In the area" lista **todos** os NPCs do prédio (sem áreas nem chips), `NPCS_PER_ROW_INDOOR` = 3 por linha, e "Routes" fica embaixo. NPCs de prédios são cadastrados sem área (`None` na tupla do seed). Por enquanto a Novice Academy não tem NPCs ("No one around").

O quadro "In the area" (cards dos NPCs) existe só nesses locais internos. Nos mapas externos os NPCs aparecem no próprio mapa: clicar em um deles leva o personagem até ele.

A tela não tem cabeçalho do personagem: nome, level, classe e zeny ficam na barra lateral, o HP nesse mesmo card (no celular, o card abre a página), e o selo "Safe Zone" à direita do nome do mapa, no card de título.
