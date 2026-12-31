# Mapas e navegação

## Rotas de mapa

O frontend tem uma única rota `/map/:mapId` (React Router); qualquer mapa do banco funciona sem reiniciar nada, e o backend não precisa estar no ar na hora de carregar o app. A navegação usa `useNavigate()`; ao voltar de uma batalha o app vai para `/map/<mapa da caçada>`.

## Tela de mapa: `frontend/src/pages/MapPage.tsx`

A rota `/map/:mapId` é única (não há mais uma rota por mapa): `MapPage` lê o `mapId` da URL, busca `GET /api/v1/maps/{id}` e mostra "Map not found" se não existir. Sem personagem selecionado, `RequireCharacter` redireciona para a seleção.

- **Mapa da cidade** (`components/TownMap.tsx`): imagem 4:3 (`maps.town_image`) com os marcadores de `map_places`; o quadro ocupa a largura da tela e quase toda a altura (em pé no celular e no tablet), e a imagem mantém o 4:3 cobrindo o quadro, cortada nas laterais em retrato (`lib/zoom.ts`); o mapa abre centrado no personagem no zoom escolhido em Settings (2× por padrão; o botão de reset volta a ele); zoom de 1× a 3× com a roda, os botões +/− e o gesto de pinça, e arrastar para mover (matemática pura em `lib/zoom.ts`; os rótulos mantêm o tamanho). Os rótulos começam **escondidos**; **View Places** mostra e eles se escondem sozinhos depois de 5 segundos.
- **Lugares** (`lib/places.ts`): `area` (só um rótulo no mapa), `building` (rota instantânea) e `exit` (rota com seta). `buildRoutes` ordena saídas, prédios e conexões sem marcador.
- **Viagem**: não há espera. O personagem anda até a saída e, ao chegar, o cliente chama `POST /characters/{id}/travel`; o servidor valida a rota, move o personagem e a tela do mapa novo abre. Outra ordem no meio do caminho cancela a ida.
- **NPCs**: `role = "vendor"` mostra **Buy** (apagado) e **Sell** (`dialogs/TradeDialog.tsx`: arraste ou toque nos itens para a venda; o total vem do servidor em `inventory/sell`). `role = "sailor"` abre o `dialogs/PortDialog.tsx` com os destinos e tarifas de `GET /ports`.
- **Grupos de monstros** (no mapa) e **Info** (canto inferior direito): clicar num monstro mostra o botão **Hunt** sobre o grupo, que chama `POST /battles/` com o `spot_id` e navega para `/battle/{id}`. **Info** lista os monstros do mapa com nome, `spawn_rate` e **Details** (`MonsterDetailsDialog`). Ao voltar da batalha o mapa abre o pop up de resultado.
- **Zonas**: só `safe` mostra rótulo ("Safe Zone"); as outras ficam só no banco.

## Caminhar no mapa

Nos mapas com imagem, o personagem anda por **tiles** isométricos, como no tabuleiro de batalha (tiles de 48×24 num palco de 1200×900 sobre a imagem; oito direções, com diagonais (sem cortar canto bloqueado); menor caminho na tela, em velocidade constante. O combate continua com quatro).

- Clique num tile livre para andar até ele. O mapa não marca o tile apontado nem mostra a grade ou o caminho; no toque, um toque já anda.
- Andar até o tile de uma saída faz a viagem (ou entra no prédio). Os botões de rota, dentro do mapa abaixo do zoom, e o rótulo da saída fazem o mesmo: o personagem caminha até a saída e viaja.
- Clicar num NPC leva o personagem até o lado dele e abre o que ele oferece (vender, navegar).
- **Setas do teclado** (`components/useArrowKeys.ts`): segurar uma seta faz o personagem andar um tile por vez na direção da tela; duas juntas andam na diagonal. Passar pela saída de um mapa viaja, como no clique. Com um pop up aberto ou digitando num campo, as setas não andam.
- O mapa abre centrado no personagem e, por padrão, só o jogador move a visão (arrastar e zoom). O botão de redefinir o zoom volta a centrar nele. O botão de **centralizar** (ao lado dos de zoom) faz a câmera acompanhar o personagem enquanto ele anda; arrastar o mapa a solta até o próximo comando de andar. A escolha fica salva no navegador (`rcs_map_follow`).
- **Portais**: cada saída para outro mapa (inclusive a porta da Academia) tem um portal animado (`components/WarpPortal.tsx`, `assets/effects/warp_portal/`). Clicar nele leva o personagem até lá e, ao chegar, ao outro mapa.
- **Monstros no mapa** (`components/MapMonsters.tsx`): os [grupos sorteados pelo servidor](sistema-de-combate.md#grupos-de-monstros-no-mapa) (`GET /maps/{id}/spots`). Cada monstro passeia a até 3 tiles do lugar do grupo (os de IA `passive`, como a Pupa, ficam parados).
- Andar levanta o personagem sentado. O botão **Sit**/**Stand** fica no canto inferior direito do mapa.
- **A URL não move o personagem:** ao abrir `/map/<id>`, a tela pergunta ao servidor onde ele está. Se o endereço foi digitado ou alterado para outro mapa, o personagem é deslogado e volta à seleção de personagem (o mesmo se uma viagem for recusada com *There is no way…*). O botão Voltar dentro do jogo apenas mostra o mapa atual.
- A posição dentro do mapa é só visual e fica no navegador (`localStorage` `rcs_map_pos_<id>`); o servidor guarda apenas o mapa. Ao chegar num mapa, o personagem aparece na saída que leva de volta ao anterior.
- Prédios não têm imagem de mapa e continuam sem caminhada.

**Onde se anda:** os mapas são desenhados a partir dos arquivos do cliente (`.gnd`, `.rsw`, `.rsm`, `.gat` e texturas) por `tools/render_ro_map.py`, que gera a imagem em `assets/maps/` e, em `backend/core/maps_data/`, o palco (4:3, do tamanho do mapa), o ponto de chegada e os tiles caminháveis. `backend/core/map_grid.py` liga cada id ao seu arquivo; NPCs e saídas ficam no tile mais próximo do lugar cadastrado no seed. O zoom cresce na proporção do palco, para os personagens abrirem do mesmo tamanho. A API manda o resultado em `grid` (`GET /maps/{id}`). No cliente: `components/MapWalkLayer.tsx` (desenho), `components/useWalker.ts` (caminhada) e `lib/tileWalk.ts` (caminhos).

```bash
python tools/render_ro_map.py <pasta do mapa> iz_ac01 --image assets/maps/iz_ac01.jpg --grid backend/core/maps_data/iz_ac01.json --spawn 100,42 --no-water
```

**O que cobre o personagem:** nos mapas internos, lustres, mesas, pilares, portas e estantes ficam **por cima** de quem está atrás ou embaixo deles. Com `--front assets/maps/<nome>_front.webp`, o gerador recorta esses objetos em pedaços e põe `front` na grade; cada ponto de um objeto tem a profundidade do chão logo abaixo dele, então o personagem cobre o que está ao norte dos pés e é coberto pelo que está ao sul; o que pende do teto cobre todos. A tela do mapa (`components/MapWalkLayer.tsx`) empilha os pedaços com os personagens. Comando completo do mapa interno (rodar na pasta do projeto):

```bash
python tools/render_ro_map.py <pasta> iz_ac01 --image assets/maps/iz_ac01.jpg --grid backend/core/maps_data/iz_ac01.json --spawn 100,42 --no-water --front assets/maps/iz_ac01_front.webp --floor 1180,355,1485,450 --floor 1180,450,1310,510 --floor 1365,450,1485,510 --floor 1180,510,1485,640
```

O mar de Izlude é animado como o da Novice Island, com a mesma `water.webp`: `--cutout` grava o mapa com o mar aberto transparente, `--water` diz qual animação vai por baixo e `--water-tile` o tamanho de cada repetição (220). Izlude é desenhada com mar e com camadas por cima do personagem só para o que é alto (`--tall 4`, em células; o padrão é 1):

```bash
python tools/render_ro_map.py <pasta izlude> izlude --image assets/maps/izlude.jpg --grid backend/core/maps_data/izlude.json --spawn 188,209 --front assets/maps/izlude_front.webp --tall 4 --cutout assets/maps/izlude_over.webp --water assets/maps/water.webp --minimap assets/maps/izlude_minimap.png
```

**Minimapa:** por enquanto só Izlude tem. É o `minimap.png` do cliente (sem a moldura e a marca vermelha), no canto superior esquerdo do mapa, com um ponto onde o personagem está (`components/MiniMap.tsx`); tocar nele não dá ordem de andar. `--minimap` grava a imagem e põe em `minimap` da grade o retângulo do palco que ela cobre.

**Pontes:** para decidir o que cobre o personagem, o piso de uma ponte é o tabuleiro em que se anda, não o fundo do mar onde os pilares se apoiam.

## Mapas existentes (seed)

| id | Nome | Zona | Arquivo do cliente | Lugares | NPCs | Conecta com |
|---|---|---|---|---|---|---|
| `novice_island` | Novice Island | `safe` | `novice_island` (cenário 3D) | Port (área, junto ao barco); Novice Academy 1F (North) | Sailor | `novice_academy_1f` |
| `izlude` | Izlude | `safe` | `izlude` | Port (área); sem saídas a pé, chega-se de barco | Sailor | nenhum (barco) |
| `novice_academy_1f` | Novice Academy 1F | `safe` | `iz_ac01` | Cafeteria, Reception (atrás do balcão da entrada) e Pulpit (áreas); Novice Island (South); Training Field (North) | Academy Vendor, Hostess, Trainer (no púlpito) | `novice_island`, `training_field` |
| `novice_academy_2f` | Novice Academy 2F | `safe` | `iz_ac02` | Novice Academy 1F (duas saídas: West Stairs e East Stairs) | — | `novice_academy_1f` |
| `training_field` | Training Field | `hostile_passive` | `clareira` (cenário 3D) | Training Post (área); 1F (saída, South); Training Field 2 (North) | Trainer | `novice_academy_1f`, `training_field_2` |
| `training_field_2` | Training Field 2 | `hostile_passive` | `campo` (cenário 3D) | Training Field (saída, South) | nenhum | `training_field` |

Só os dois campos de treino têm monstros para caçar: a Training Field (Poring 40%, Pupa 10%, Lunatic 30%, Fabre 20%) e a Training Field 2 (Poring 60%, Wilow 30%, Picky 10%; imagem `clareira_2`, com trilha de barro, `--canopy 0 --spawn 27,50`; a cena vem da pasta `training_field_2` das sprites, com seu `gerar_cena.py`). Sobre a primeira: o acesso a ela fica acima e à direita do Trainer, no púlpito do 1F (chão liberado no `render_ro_map.py` com `--floor 1180,355,1485,450 --floor 1180,450,1310,510 --floor 1365,450,1485,510 --floor 1180,510,1485,640`). A imagem dela é desenhada por `tools/render_scene.py <pasta clareira> --image assets/maps/clareira.jpg --grid backend/core/maps_data/clareira.json`, a partir de `cena.json`, `cena.bin` e texturas; os troncos bloqueiam a passagem. A Novice Island é um rochedo com a Academia no centro, desenhada por `tools/render_scene.py <pasta ilha_inicial>/cena --image assets/maps/novice_island.jpg --grid backend/core/maps_data/novice_island.json --width 1600 --unit 5.5 --south 15 --spawn 10,100`; a cena vem de `gerar_cena.py`, na pasta `ilha_inicial` das sprites (`python gerar_cena.py <Sprites Ragnarok> <tools do projeto>`). O mar usa as cores da textura de `water/water_0` (uma malha `agua` com `cor` na cena) e é **animado** no jogo: com `--cutout assets/maps/novice_island_over.webp --water assets/maps/water.webp`, o gerador grava também a ilha com o mar aberto transparente e a água animada (32 quadros), e põe `water` na grade; a tela do mapa (`components/TownMap.tsx`) repete a animação por baixo desse recorte. `town_image` continua sendo a imagem parada. Anda-se só no topo do rochedo, na escada e no píer onde está o barco (os polígonos `livre` da cena); o prédio, os troncos, as pedras da beirada, a parede do rochedo e o mar não são caminháveis. O Sailor leva de barco para Izlude por 900z (Alberta, 1500z, ainda sem mapa); de Izlude, a volta para a Novice Island é grátis, para ninguém ficar preso sem dinheiro. Os destinos e tarifas estão em `core/ports.py`; o servidor só aceita a viagem de quem está numa cidade com barco, e o pop up não lista o mapa atual.

Todo personagem novo começa em `novice_island`, ao lado do barco (o `spawn` da grade; quem chega do Novice Academy 1F aparece na porta da Academia). Mapas que saem do `MAPS` são apagados pelo seed e quem estava neles vai para `novice_island`.

## Telas internas (prédios)

Um mapa com `parent` (prédio) não mostra o mapa da cidade: a coluna da esquerda tem só o `title_card` e a imagem do lugar, "In the area" lista os NPCs e as rotas ficam sobre a imagem. Hoje nenhum mapa do seed é desse tipo.

A tela não tem cabeçalho do personagem: nome, level, classe e zeny ficam na barra lateral, o HP nesse mesmo card (no celular, o card abre a página), e o selo "Safe Zone" ao lado do nome do mapa, num card pequeno no canto superior esquerdo, dentro da área do mapa (o minimapa fica abaixo dele).

A sala redonda separada (canto superior direito) da Novice Academy 1F foi apagada da imagem `assets/maps/iz_ac01.jpg`. Se o mapa for gerado de novo com `tools/render_ro_map.py`, ela volta e precisa ser apagada outra vez.

As velas e os mastros do barco da Novice Island ficam na frente dos personagens: são um recorte da imagem (`assets/maps/novice_island_front.webp`, contornos traçados à mão) declarado em `front` de `core/maps_data/novice_island.json`. Se a ilha for gerada de novo com `tools/render_scene.py`, o `front` some do JSON e o recorte precisa ser refeito.

## Novice Academy 2F

O andar superior (`iz_ac02`) tem o corredor com as duas descidas, dez salas e o salão do fundo, todos ligados **a pé**. O 1F tem um portal no pé de cada escada; quem sobe ou desce por uma chega pela correspondente.

No arquivo do cliente o corredor, as salas e o salão ficam separados (o jogo original os liga por portais). Aqui o mapa é remontado por `tools/layouts/iz_ac02.json`: o corredor é alongado para que cada par de braços termine na porta de duas salas, e o salão encosta na ponta norte.

```bash
python tools/render_ro_map.py <pasta iz_ac02> iz_ac02 --image assets/maps/iz_ac02.jpg --grid backend/core/maps_data/iz_ac02.json --spawn 88,34 --no-water --front assets/maps/iz_ac02_front.webp --layout tools/layouts/iz_ac02.json
```

`--layout` corta o mapa em pedaços e os recoloca: cada entrada tem `from` (retângulo em células do `.gat`: x0, y0, x1, y1) e `move` (dx, dy, pares), e um pedaço pode ser repetido (é assim que o corredor cresce). `--spawn` já é dado nas coordenadas do mapa remontado. As salas ainda não têm NPCs.

## Figurantes

Para dar vida, cada mapa com grade tem personagens que parecem outros jogadores (`frontend/src/components/MapBots.tsx`): andam, sentam, param ao lado de um NPC (com o balão "...") e saem e entram pelos caminhos para outros mapas. São só enfeite: existem apenas no navegador, o servidor não sabe deles e não dá para clicar neles. O seu personagem é o único com o nome sobre a cabeça.

- Na Novice Island, na Academy (1F e 2F) e nos Training Fields só há **Novices**, masculinos e femininos. Nos demais mapas (Izlude), qualquer classe.
- A quantidade cresce com o tamanho do mapa, de 4 a 16. Além desses, a **Hostess** e o **Trainer** têm 6 cada um que ficam sempre por perto (`CROWDS`). As cabeças são sorteadas entre as 32 de cada gênero, e cerca de um terço dos Novices usa o **Freshman Hat**.
- Cada mapa mantém os mesmos figurantes enquanto a página do jogo estiver aberta.
