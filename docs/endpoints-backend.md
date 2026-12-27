# Endpoints do backend

Todas as rotas ficam sob o prefixo `/api/v1` (`settings.API_V1_STR`) e respondem em `http://localhost:8001`. Com o servidor no ar, `http://localhost:8001/docs` mostra a documentação interativa gerada pelo FastAPI (Swagger), onde dá para testar cada rota.

## Como as rotas são montadas

1. `backend/main.py` cria o `FastAPI` e inclui `api_router` com o prefixo `/api/v1`.
2. `backend/api/v1/api.py` monta um roteador por domínio:

| Prefixo | Roteador | Arquivo |
|---|---|---|
| `/characters` | `characters_router` | `api/v1/endpoints/characters.py` |
| `/maps` | `maps_router` | `api/v1/endpoints/maps.py` |
| `/battles` | `battles_router` | `api/v1/endpoints/battles.py` |

3. Cada endpoint recebe a sessão do banco com `db: AsyncSession = Depends(get_session)` (`core/deps.py`).
4. O formato de entrada e saída é validado pelos schemas Pydantic de `backend/schemas/`. Um corpo inválido gera **422 Unprocessable Entity** automaticamente.

Erros de negócio usam `HTTPException` e chegam ao cliente como `{"detail": "<mensagem>"}`.

---

## Personagens: `api/v1/endpoints/characters.py`

### `POST /api/v1/characters/`: criar personagem

Função: `post_character`. Status de sucesso: **201**.

Corpo (`CharacterSchemaCreate`):
```json
{ "name": "Midrway", "gender": "male", "hair": 1 }
```

`gender` (`male`/`female`) e `hair` (número da cabeça; **422** se não existir) são opcionais. Todo o resto vem dos `default` de `CharacterModel`: job `Novice`, level 1, exp 0, hp/max_hp 50, max_sp 10, zeny 0, mapa atual `Academy Port` (`academy_port`). A bolsa começa vazia.

Resposta (`CharacterSchemaResponse`):
```json
{
  "id": 1, "name": "Midrway", "job": "Novice", "level": 1, "exp": 0, "exp_progress": 0, "exp_needed": 100, "exp_next_level": 100,
  "hp": 50, "max_hp": 50, "max_sp": 10, "zeny": 0,
  "current_map": "Novice Island", "current_map_id": "novice_island",
  "gender": "male", "hair": 1, "sheet": "novice_male+1_male", "head": "1_male", "sitting": false
}
```

`hp` é o HP **atual**, já contando o que foi recuperado sentado.

### `PUT /api/v1/characters/{character_id}/skills`: distribuir pontos de skill

Corpo `{"levels": {"Bash": 5, "Endure": 2}}` com os níveis de todas as skills (o que não vier fica em 0). **422** para skill de outra classe, nível fora de 0–10 ou mais pontos do que `nível − 1`. Toda resposta de personagem traz `skill_points` (livres) e, em cada skill, `level`, `max_level` (0 = inata) e `effects` (o que faz em cada nível). Ver [Skills](skills.md).

### `PUT /api/v1/characters/{character_id}/attributes`: distribuir pontos

Corpo com os seis atributos (`{"str","agi","vit","int","dex","luk"}`, 1 a 99). **422** se o total gasto passar de `3 × (nível − 1)`; **404** se o personagem não existir. Devolve o personagem, abandona caçadas em aberto e limita o HP ao novo máximo. Toda resposta de personagem traz `attributes`, `attribute_points`, `stats` (valores derivados) e `skills`. Ver [Atributos](atributos.md).

### `POST` e `DELETE /api/v1/characters/{character_id}/sit`: sentar e levantar

Devolvem o personagem. Sentado, ele recupera 5 de HP a cada 2 s (`core/rest.py`). Sentar descarta uma caçada aberta; **409** enquanto o personagem está viajando.

> `zeny` é um número inteiro (`Integer` no banco, `int` no schema), sem casas decimais. Nas telas aparece com ponto como separador de milhar (`1.234.567z`).

Não há validação de nome vazio, tamanho ou duplicidade no backend. O frontend só impede nome em branco.

### `GET /api/v1/characters/`: listar personagens

Função: `get_characters`. Status: **200**. Devolve uma lista de `CharacterSchemaResponse` com todos os personagens do banco. Não há separação por conta ou usuário.

### `GET /api/v1/characters/{character_id}`: buscar um personagem

Função: `get_character_by_id`. Status: **200**, ou **404** `{"detail": "Character not found"}`.

O frontend ainda não usa esta rota.

### `POST /api/v1/characters/{character_id}/travel`: ir para outro mapa

Corpo: `{ "map_id": "training_field_1" }`. O servidor confere que existe rota do mapa atual até o destino (saída, mapa pai ou conexão; **422** `There is no way from ...` se não existir), levanta o personagem, move-o na hora e devolve o personagem. A caminhada até a saída acontece só na tela.

> Removidos: `POST .../battle-result` (o resultado agora sai de `POST /battles/{id}/finish`, calculado a partir das mortes registradas no servidor) e `PATCH .../place` (substituído pelo fluxo de viagem acima).

---

## Inventário: `api/v1/endpoints/inventory.py`

Montado com o prefixo `/characters`, ao lado das rotas de personagem. Regras dos slots em [Inventário](inventario.md).

### `GET /api/v1/characters/{character_id}/battles`: histórico de batalhas

As **10 últimas** caçadas do personagem, da mais nova para a mais antiga (**404** se o personagem não existe). Cada item traz `outcome` (`victory`/`defeat`/`left`), `map_name`, `rounds`, `duration`, `damage_dealt`, `damage_taken`, `exp_gained`, `exp_lost`, `level_up`, `hp_start`, `hp_end`, `monsters`, `drops`, `stats` e o `log` completo. Veja [Histórico de batalhas](historico-de-batalhas.md).

### `GET /api/v1/characters/{character_id}/inventory`: itens do personagem

Função: `get_inventory`. Status: **200** ou **404** (`Character not found`).

Resposta: lista de `InventoryEntrySchema`, um por item, na bolsa ou equipado:
```json
[ { "id": 1, "slot": "bag_0", "amount": 8,
    "item": { "id": "jellopy", "name": "Jellopy", "type": "Misc", "description": "…", "drop_rate": 70.0,
              "icon": "items/jellopy/icon.png", "collection": "items/jellopy/collection.png" } },
  { "id": 3, "slot": "bag_1", "amount": 2,
    "item": { "id": "apple", "name": "Apple", "type": "Misc", "description": "…", "drop_rate": 2.0,
              "icon": "items/apple/icon.png", "collection": "items/apple/collection.png" } } ]
```

Slots vazios não aparecem. `slot` é `bag_0`…`bag_39` ou um slot de equipamento (`head`, `armor`, `right_hand`, `left_hand`, `garment`, `shoes`, `accessory_1`, `accessory_2`).

### `POST /api/v1/characters/{character_id}/inventory/move`: mover um item

Função: `move_item`. Status: **200**, **404** (`Character not found` / `No item in that slot`) ou **422** (`Invalid slot` / `Item does not fit that slot`).

Corpo (`InventoryMoveSchema`): `{ "from_slot": "bag_0", "to_slot": "right_hand" }`. O item de `from_slot` vai para `to_slot`; se `to_slot` já tiver um item, os dois trocam. Um slot de equipamento só aceita o `type` certo (hoje, nenhum: só existem itens Misc), e isso vale para os dois lados da troca. Resposta: o inventário inteiro, já salvo (mesmo formato do `GET`).

### `DELETE /api/v1/characters/{character_id}/inventory/{entry_id}`: destruir um item

Função: `destroy_item`. Status: **200** ou **404** (`Character not found` / `Item not found`, inclusive quando a entrada é de outro personagem).

`entry_id` é o `id` da entrada do inventário (não o id do item). Apaga a entrada inteira, ou seja, a pilha toda, esteja ela na bolsa ou num slot de equipamento. Não há como desfazer. Resposta: o inventário inteiro, já salvo (mesmo formato do `GET`). O frontend chama esta rota pelo botão Destroy do inventário, depois do pop up de confirmação.

---

## Mapas: `api/v1/endpoints/maps.py`

### `GET /api/v1/maps/`: listar mapas

Função: `get_maps`. Status: **200**. Resposta: lista de `MapSchemaSummary`.

```json
[ { "id": "training_grounds", "name": "Novice Academy" },
  { "id": "training_field_1", "name": "Training Field 1" } ]
```

O frontend usa esta rota na inicialização (`MapService.get_map_ids_sync`) para registrar uma rota por mapa.

### `GET /api/v1/maps/{map_id}/spots?character_id=`: grupos de monstros

Lista `[{id, tile, monsters: [nomes]}]`, como este personagem os enfrentaria (o party aumenta cada grupo). **404** se o mapa ou o personagem não existe.

### `GET /api/v1/maps/{map_id}`: detalhes de um mapa

Função: `get_map_by_id`. Status: **200**, ou **404** `{"detail": "Map not found"}`.

A consulta carrega de forma antecipada (`selectinload`) os NPCs, os lugares (com o mapa de destino das saídas), os spawns de monstros (com o monstro) e as conexões (com o mapa de destino). `to_response()` transforma isso num dict achatado (`MapSchemaResponse`):

```json
{
  "id": "training_field_1",
  "name": "Training Field 1",
  "level_range": "1 - 10",
  "parent_map": null,   // prédios: { "map_id": "academy_square", "name": "Academy Square" }
  "town_image": "maps/training_field_1.jpg",
  "background_image": "maps/backgrounds/forest.jpg",
  "about": "...",
  "zone": "hostile_passive",
  "places": [
    { "id": 18, "name": "Novice Academy", "kind": "area", "icon": "training",
      "x": 0.3, "y": 0.66, "direction": null, "target": null },
    { "id": 19, "name": "Academy Square", "kind": "exit", "icon": "exit",
      "x": 0.63, "y": 0.9, "direction": "Southeast",
      "target": { "map_id": "academy_square", "name": "Academy Square",
                  "level_range": "1 - 10", "zone": "safe" } }
  ],
  "npcs": [ { "name": "Trainer", "image": "npcs/trainer.gif", "place_id": 18,
              "greeting": "Ready to train? Monsters roam these woods." } ],
  "monsters": [
    { "name": "Poring",  "sheet": "poring",  "spawn_rate": 50 },
    { "name": "Lunatic", "sheet": "lunatic", "spawn_rate": 25 },
    { "name": "Fabre",   "sheet": "fabre",   "spawn_rate": 25 }
  ],
  "navigation": [
    { "name": "Academy Square", "map_id": "academy_square", "level_range": "1 - 10" }
  ]
}
```

`monsters` lista **todos** os monstros do mapa. `MonsterSchema` expõe `name`, `sheet`, `level`, `base_exp`, `spawn_rate` e `details`: os valores que o botão Details do card mostra (`max_hp`, `base_ap`, `ai` e os valores de combate de `MONSTER_STATS`: `attack`, `defense`, `hit`, `flee`, `critical`, `aspd`...).

`grid` (`core/map_grid.py`) traz os tiles caminháveis e o tile de cada saída e NPC, ou `null` nos mapas sem caminhada ([Mapas](mapas-e-navegacao.md)). `places` vem de `place_to_dict`: `x`/`y` são o centro do marcador em fração da imagem, e `target` só existe nas saídas (`kind: "exit"`). Os `id` dos lugares mudam a cada seed (eles são regravados); `npcs[].place_id` aponta para eles na mesma resposta.

---

## Batalhas: `api/v1/endpoints/battles.py`

A batalha vive **na memória do servidor** (`core/battle_engine.py`, registro `BATTLES`, TTL de 2 h, máximo de 500) e o cliente só envia as ações do herói. Toda resposta de ação é `{ "events": [...], "state": {...} }`.

### `POST /api/v1/battles/`: iniciar uma caçada

O corpo leva `character_id`, `map_id` e `spot_id` (o grupo escolhido no mapa); **409** `Those monsters are gone` se ele não existe mais.

Status **201**. Corpo: `{ "character_id": 1, "map_id": "training_clearing", "spot_id": "a1b2c3d4" }`. Erros: **404** (personagem, job ou mapa), **409** `Equip a weapon first` (nenhuma arma que a classe possa usar nas mãos), **409** `No HP left: sit down to recover first`, **422** (o personagem não está nesse mapa). O servidor usa os monstros do grupo escolhido, levanta o personagem, posiciona as unidades (o herói com o HP que tem) e devolve `{ "events": [], "state" }`.

`state` traz: `id`, `map_id`, `board` (geometria 10×10, tile 96×48, palco 1100×700), `units` (herói e monstros com `col`, `row`, `facing`, HP, AP, skills, `sheet`), `turn_order`, `current_unit`, `round`, `winner`, `turn_duration`, `time_left`, `skills`, `sheets` (JSON dos sprite sheets, só na resposta inicial), `log`, `background_image`, e, no turno do herói, `reachable` (tile → caminho) e `attack_tiles` (skill → tiles). Por isso o cliente não precisa de regra nenhuma para saber onde se pode andar ou atacar.

### Ações do herói

| Rota | Corpo | Efeito |
|---|---|---|
| `GET /battles/{id}` | — | estado atual |
| `POST /battles/{id}/move` | `{col, row}` | anda pelo menor caminho (1 AP por tile) |
| `POST /battles/{id}/attack` | `{target_id, skill}` | ataca (mesma linha/coluna, dentro do alcance) |
| `POST /battles/{id}/end-turn` | — | encerra o turno; os monstros jogam |
| `POST /battles/{id}/timeout` | — | o relógio acabou (**409** se ainda não passou do prazo + 1,5 s de tolerância) |
| `DELETE /battles/{id}` | — | Leave: encerra sem resultado (204); o dano recebido continua. A caçada entra no histórico como `left` |

Eventos (`events[]`): `move`, `attack`, `turn`, `end`; cada um leva `log` com as linhas de log geradas. O prazo do turno é `agora + 30 s + duração da animação dos eventos`. Ações fora de hora ou inválidas devolvem **409/422** com o motivo em `detail`.

### `POST /api/v1/battles/{id}/finish`: fechar a caçada

Só depois que `state.winner` existe (**409** `The battle is not over`) e **uma única vez** (**409** `already settled`; depois a batalha some). O servidor liquida a caçada com as mortes que ele mesmo registrou (`core/settlement.py`): na vitória paga a EXP de todos os monstros e sorteia os drops; na derrota tira 20% da EXP do nível. Resposta:

```json
{ "victory": true, "damage_dealt": 60, "monsters": [{"name": "Poring", "damage": 60}],
  "damage_taken": 10, "exp_gained": 24, "exp_lost": 0, "level_up": null,
  "drops": [{"item_id": "jellopy", "name": "Jellopy", "icon": "items/jellopy/icon.png", "amount": 2}],
  "drops_lost": [], "character": { "...CharacterSchemaResponse..." } }
```

Se o personagem **sobe de nível**, o HP dele é enchido (o `character` da resposta já vem com o HP novo). Ao fechar, a caçada também é gravada no histórico ([Histórico de batalhas](historico-de-batalhas.md)).

Veja [Regra de experiência](regra-de-experiencia.md) e [Progressão de level](progressao-de-level.md).

---

## Portos, sprites e configuração

- `GET /api/v1/ports/` → `{ "boat_image", "destinations": [{name, fare, map_id}] }` (`core/ports.py`: Izlude 900z, Alberta 1500z, Novice Island 0z; `map_id` nulo = ainda não existe). `POST /ports/sail` dá 409 para quem não está numa cidade com barco ou já está no destino.
- `POST /api/v1/ports/sail` → cobra a passagem e devolve `{ "character" }` (erros se faltar zeny ou o destino não existir).
- `GET /api/v1/sprites/{name}` → JSON do sprite sheet (`core/sprites.py`, em cache até o backend reiniciar).
- `GET /api/v1/game/config` → `{ "inventory": { rows, columns, tab_size, ... } }` com o layout da bolsa.
- `GET /api/v1/game/appearance` → `{ "genders": [{ "id", "hairs": [{ "hair", "head", "sheet" }] }] }`, as aparências da tela de criação.

---

## Administração: `api/v1/endpoints/admin.py`

Rotas do painel de gerenciamento, com o prefixo `/api/v1/admin` e sem login: opções dos formulários, personagens, monstros (com drops), classes, itens e sprite sheets. Estão descritas em [Painel de gerenciamento](gerenciamento.md#api-de-administração). O backend também serve a pasta `assets/` em `/assets/...`.

---

## Resumo

| Método | Rota | Função | Sucesso | Erros |
|---|---|---|---|---|
| POST | `/api/v1/characters/` | `post_character` | 201 | 422 |
| GET | `/api/v1/characters/` | `get_characters` | 200 | n/a |
| GET | `/api/v1/characters/{character_id}` | `get_character_by_id` | 200 | 404 |
| DELETE | `/api/v1/characters/{character_id}` | `delete_character` | 204 | 404 |
| POST | `/api/v1/characters/{character_id}/travel` | `post_travel` | 200 | 404, 422 |
| POST / DELETE | `/api/v1/characters/{character_id}/sit` | sentar / levantar | 200 | 404, 409 |
| GET | `/api/v1/characters/{character_id}/battles` | `get_battles` | 200 | 404 |
| GET | `/api/v1/characters/{character_id}/inventory` | `get_inventory` | 200 | 404 |
| POST | `/api/v1/characters/{character_id}/inventory/move` | `move_item` | 200 | 404, 422 |
| POST | `/api/v1/characters/{character_id}/inventory/sell` | `sell_items` | 200 | 404, 422 |
| DELETE | `/api/v1/characters/{character_id}/inventory/{entry_id}` | `destroy_item` | 200 | 404 |
| GET | `/api/v1/maps/` | `get_maps` | 200 | n/a |
| GET | `/api/v1/maps/{map_id}` | `get_map_by_id` | 200 | 404 |
| GET | `/api/v1/maps/{map_id}/spots` | `get_spots` | 200 | 404 |
| POST | `/api/v1/battles/` | `start_battle` | 201 | 404, 409, 422 |
| GET | `/api/v1/battles/{id}` | `get_battle` | 200 | 404 |
| POST | `/api/v1/battles/{id}/move`, `/attack`, `/end-turn`, `/timeout` | ações do herói | 200 | 404, 409, 422 |
| POST | `/api/v1/battles/{id}/finish` | `finish` | 200 | 404, 409 |
| DELETE | `/api/v1/battles/{id}` | `leave` | 204 | 404 |
| GET | `/api/v1/ports/`, POST `/api/v1/ports/sail` | portos | 200 | 404, 422 |
| GET | `/api/v1/sprites/{name}` | sprite sheet | 200 | 404 |
| GET | `/api/v1/game/config` | layout da bolsa | 200 | n/a |
| GET | `/api/v1/game/appearance` | sexos e cabeças | 200 | n/a |

A EXP muda só em `battles/{id}/finish`; o lugar do personagem só por `travel` (e `ports/sail`); os itens só por `inventory/move`, `inventory/sell` e `DELETE .../inventory/{entry_id}`.

## Como adicionar um endpoint

1. Crie ou edite um arquivo em `backend/api/v1/endpoints/` com `router = APIRouter()`.
2. Defina schemas em `backend/schemas/` para a entrada e a saída.
3. Use `db: AsyncSession = Depends(get_session)` para acessar o banco.
4. Se for um domínio novo, registre o roteador em `backend/api/v1/api.py` com `include_router(..., prefix="/<dominio>")`.
5. No frontend, crie um método no service do domínio (ou um service novo) usando o `api` de `services/api_client.py`.
