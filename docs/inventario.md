# Inventário

A tela **Inventory** (`/inventory`) mostra o que o personagem carrega. Abre pelo botão "Inventory" do sidebar.

## Layout

- No topo, à esquerda, o título "Inventory".
- **Esquerda: a bolsa.** 8 linhas × 5 colunas = 40 slots, numerados da esquerda para a direita, de cima para baixo (`bag_0` é o canto superior esquerdo, `bag_39` o inferior direito). Abaixo dos slots, no canto inferior direito, o zeny do personagem: só o ícone e o valor, sem a moldura do badge (`zeny_amount`).
- **Direita: os equipamentos.** O sprite do personagem de pé, de frente (clip `stand_s`, o mesmo do perfil), com 4 slots à esquerda e 5 à direita:

| Lado esquerdo | Lado direito |
|---|---|
| Head (`head`) | Face (`face`) |
| Body (`armor`) | Robe (`garment`) |
| R-Hand (`right_hand`) | Shoes (`shoes`) |
| Accessory (`accessory_1`) | L-Hand (`left_hand`) |
| | Accessory (`accessory_2`) |

O personagem está de frente para o jogador, por isso a mão direita fica do lado esquerdo da tela.

Cada item aparece com o ícone (`icon`, 24×24 desenhado em cerca de 1,6×, 38 px) e, em pilhas, a quantidade no canto. Passar o mouse mostra o nome e a quantidade.

## Detalhes do item

A descrição do item abre num pop up (`components/item_details_dialog.py`) com a imagem de coleção (`collection`, 75×100 desenhada em 1,5×), o nome, o tipo, a quantidade (em pilhas) e a descrição. Há dois jeitos de abrir:

- **Botão direito** sobre o item.
- **Clicar** no item para selecioná-lo (o slot ganha borda dourada; clicar de novo desmarca) e apertar o botão **Details**: só um ícone de livro, sem texto, no canto inferior esquerdo, abaixo da bolsa. Sem item selecionado, o botão não faz nada. A seleção acompanha o item quando ele é arrastado.

## Destruir um item

Ao lado do Details fica o botão **Destroy**: só um ícone de lixeira, sem texto (desabilitado na Novice Knife, que não pode ser destruída). Ele descarta o item selecionado, na bolsa ou equipado, e destrói a **pilha inteira**.

Antes, abre um pop up de confirmação (`components/destroy_item_dialog.py`) com o ícone e a pergunta "Are you sure you want to destroy Jellopy x8? This cannot be undone.":

- **Cancel**: fecha o pop up e o item fica.
- **Destroy**: o item some da tela na hora e o backend o apaga (`DELETE /characters/{id}/inventory/{entry_id}`). Não há como desfazer.

Sem item selecionado, o botão não faz nada.

## Arrastar itens

**Duplo clique** (ou dois toques) num item da aba Equips o equipa (`POST /characters/{id}/inventory/equip`): a arma vai para a R-Hand, um acessório para o primeiro espaço livre e o resto para o seu slot; o que estava lá volta para a bolsa, no lugar do item. Se a classe não puder usá-lo, a tela diz por quê. Duplo clique num item **equipado** o desequipa (`.../inventory/unequip`): ele vai para o primeiro espaço livre da aba Equips.

Todo item, na bolsa ou equipado, pode ser arrastado para outro slot:

- **Slot vazio**: o item vai para lá.
- **Slot ocupado**: os dois itens trocam de lugar.
- **Slot de equipamento**: só aceita itens do tipo certo. Se o item não couber, ou se a troca mandaria para um slot de equipamento um item que não cabe nele, o item volta para onde estava.

| Slot | Aceita o `type` |
|---|---|
| `head` | Helmet |
| `armor` | Armor |
| `right_hand` | armas: Sword, Rod, Axe, Dagger, Mace, Spear, Bow |
| `left_hand` | armas e Shield |
| `face` | Face (ainda sem itens) |
| `garment` (Robe) | Cape |
| `shoes` | Boots |
| `accessory_1`, `accessory_2` | Accessory |
| `bag_0` … `bag_159` | só itens da aba do slot: `bag_0`–`bag_39` Equips, `bag_40`–`bag_79` Item, `bag_80`–`bag_119` Misc, `bag_120`–`bag_159` Cards |

Hoje só existem itens Misc, então os slots de equipamento ainda não aceitam nada.

A regra está em `backend/core/inventory_rules.py` (`EQUIP_SLOTS`, `can_hold`), e o backend é a única fonte da regra. Ao soltar o item, a tela faz uma troca otimista só para parecer instantâneo, envia o movimento ao backend e, quando a resposta chega, ela **substitui** o estado local. Se o backend recusar, a tela recarrega o inventário.

Equipar ainda **não muda atributos** nem o sprite do personagem; por enquanto só guarda onde cada item está.

## Itens

Cada item (`items`, `ItemModel`, definido em `ITEMS` no `seed_data.py`) tem:

| Atributo | Coluna | Observação |
|---|---|---|
| Nome | `name` | |
| Tipo | `type` | **Item** (usáveis), **Misc** (materiais) ou **Card**; depois virão Helmet, Armor, Cape, Boots, Sword, Rod, Axe… (equipamentos) |
| Descrição | `description` | aparece no pop up de detalhes |
| Valor de venda | `sell_price` | zeny que um comerciante paga por uma unidade (inteiro; 0z em todos os itens por enquanto, ajustado no painel de gerenciamento; o seed não sobrescreve o valor; uma carta nova começa em 1z, `CARD_SELL_PRICE`). Aparece nos detalhes do item, sempre com a unidade `z` |
| Taxa de drop | `drop_rate` | taxa padrão em porcentagem (70 = 70%); cada monstro pode ter outra (`monster_drops.drop_rate`) |

E dois assets em `assets/items/<id>/`: `icon.png` (24×24, o ícone da bolsa) e `collection.png` (75×100, a imagem dos detalhes). **Todas as cartas** (ids terminados em `_card`) usam os mesmos dois arquivos, em `assets/items/cards/`; ao criar uma carta nova basta usar um id como `lunatic_card`, sem criar pasta.

Itens atuais (todos drops do Poring):

| Item | Tipo | Taxa de drop |
|---|---|---|
| Jellopy | Misc | 70% |
| Empty Bottle | Misc | 15% |
| Apple | Item | 2% |
| Poring Card | Card | 1% |

Toda carta de monstro usa a taxa de **1%** (`CARD_DROP_RATE`, em `backend/core/drop_rules.py`).

`character_items` (`CharacterItemModel`) guarda cada item de um personagem, com `slot` e `amount`. O par (personagem, slot) é único. Itens Item, Misc e Card se empilham: um drop de um item que já está na bolsa soma na mesma pilha.

Personagens começam com a bolsa vazia e **sem nenhum equipamento ou arma**. A **Novice Knife** é entregue pelo Weapon Maintainer na segunda etapa da quest First Steps; até lá um Novice novo não pode caçar.

### A arma do Swordman: Basic Sword

Espada de uma mão (`Sword`, arte em `assets/items/basic_sword/`), `job = "Swordman"`, 0z, sem venda nem destruição, definida junto da faca em `STARTERS` (`core/starter.py`). O Swordman a recebe quando o backend sobe ou quando o painel muda a classe do personagem; ela vai para a bolsa e o jogador a equipa. Na troca de classe, o que a nova classe não usa sai do corpo para a bolsa. Com ela, a Sword Mastery vale ([Skills](skills.md)).

### A arma inicial: Novice Knife

Definida em `backend/core/starter.py` (e incluída em `ITEMS` no seed). É uma adaga (`Dagger`) com arte própria em `assets/items/novice_knife/`.

- **Venda:** 0z. Não pode ser vendida nem destruída (`permanent`), para o personagem nunca ficar sem como caçar.
- **Exclusiva do Novice:** o item tem `job = "Novice"`; outra classe não consegue equipá-la (**422** `Only a Novice can equip Novice Knife`).
- **Pode ser desequipada** e guardada na aba Equips.
- **Caçar exige arma equipada:** sem uma arma utilizável pela classe em `right_hand` ou `left_hand`, o `POST /battles/` responde **409** `Equip a weapon first`. No mapa, o botão **Hunt** fica desabilitado, com o aviso **No weapon equipped** ao lado (campo `armed` do personagem, calculado no backend; o mapa recarrega o personagem ao abrir).
- **Personagens antigos:** quem já tem a faca continua com ela; o backend não a entrega mais a nenhum Novice.
- A faca não soma ataque: armas em si não alteram os valores de combate (só as Masteries do Swordman). Itens que saem de `ITEMS` são apagados pelo seed, inclusive das bolsas.

### A arma do Mage: Basic Rod

O Mage começa com a **Basic Rod** (`basic_rod`, tipo `Rod`), com as mesmas regras da Basic Sword: 0z, não pode ser vendida nem destruída e só o Mage a equipa.

### As armas do Archer, do Acolyte e do Thief

Com as mesmas regras: **Basic Bow** (`basic_bow`, `Bow`), **Basic Mace** (`basic_mace`, `Mace`) e **Basic Dagger** (`basic_dagger`, `Dagger`), com os ícones do cliente. O arco atira a distância ([Skills](skills.md)).

## Drops

`monster_drops` (`MonsterDropModel`) diz quais itens cada monstro dropa (a lista `drops` do monstro em `MONSTERS`, no seed). A chance é a `drop_rate` **do próprio vínculo** (cada monstro tem a sua para o mesmo item); a `drop_rate` do item é só o valor inicial ao adicionar o drop.

Numa **vitória**, o backend (`POST /characters/{id}/battle-result`) sorteia, para **cada monstro morto**, **cada item** que ele dropa, uma vez (`roll_drops`, em `core/drop_rules.py`). Exemplo: 3 Porings fazem 3 sorteios de Jellopy a 70%, 3 de Empty Bottle a 15% etc. Os itens que caem vão para a bolsa (`give_item`, em `core/inventory.py`): primeiro para a pilha que já existe, senão para o primeiro slot livre. Se a bolsa estiver cheia, o item se perde.

Derrota e Leave não dão itens.

O pop up de resultado da vitória lista os itens em **Items** (ícone, nome e quantidade), ou "No items dropped". O que não coube aparece em "Bag full, left behind".

## Rotas

- `GET /api/v1/characters/{id}/inventory`: lista os itens com seus slots.
- `POST /api/v1/characters/{id}/inventory/move`: `{ "from_slot": "bag_0", "to_slot": "right_hand" }`.
- `POST /api/v1/characters/{id}/inventory/equip`: `{ "from_slot": "bag_0" }` (duplo clique).
- `POST /api/v1/characters/{id}/inventory/unequip`: `{ "from_slot": "head" }` (duplo clique num item equipado).
- `POST /api/v1/characters/{id}/inventory/sell`: `{ "items": [{ "entry_id": 12, "amount": 3 }] }`. Vende itens da mochila a um vendedor: o personagem recebe a soma de `sell_price` x `amount` em zeny, as unidades saem da mochila (a pilha esvaziada some) e a resposta traz `{ total, character, inventory }`. Tudo é validado antes (item inexistente 404; quantidade maior que a pilha, item repetido ou equipado 422), então uma linha ruim não vende nada.
- `DELETE /api/v1/characters/{id}/inventory/{entry_id}`: destrói um item (a pilha inteira).

Veja [Endpoints do backend](endpoints-backend.md#inventário-apiv1endpointsinventorypy).

## Arquivos

| Arquivo | Papel |
|---|---|
| `frontend/src/pages/Inventory.tsx` | A tela: bolsa, equipamentos, arrastar e soltar por eventos de ponteiro (mouse e toque), seleção, botão Details e botão direito |
| `frontend/src/dialogs/ItemDialogs.tsx` | Pop ups de detalhes do item e de confirmação do Destroy |
| `frontend/src/api/endpoints.ts` | Chamadas à API do inventário; o layout da bolsa vem de `GET /game/config` |
| `backend/api/v1/endpoints/inventory.py` | Rotas de leitura e de movimento |
| `backend/core/inventory_rules.py` | Tamanho da bolsa, slots de equipamento, tipos que empilham, primeiro slot livre |
| `backend/core/inventory.py` | `give_item`: coloca itens na bolsa |
| `backend/core/drop_rules.py` | `roll_drops` e `CARD_DROP_RATE` |
| `backend/models/items_model.py`, `character_item_model.py`, `monster_drop_model.py` | Tabelas `items`, `character_items` e `monster_drops` |
| `assets/items/<id>/` | `icon.png` e `collection.png` de cada item; `assets/items/cards/` vale para todas as cartas |

## Abas da bolsa

A bolsa tem **4 abas**, cada uma com a sua grade de 8 × 5 slots: **Equips** (qualquer tipo que não seja Item, Misc ou Card), **Item**, **Misc** e **Cards** (`TABS` em `core/inventory_rules.py` e `services/inventory_service.py`). Os slots são numerados por todas as abas (a aba N começa em `bag_{N × 40}`). Um item só entra nos slots da aba do seu `type` (`can_hold`, no backend e no frontend); `give_item` coloca o drop no primeiro slot livre da aba dele, e uma aba cheia faz o drop ser perdido (`drops_lost`). Ao rodar o seed, itens que estavam na aba errada (por exemplo, depois de mudar o tipo de um item) vão para o primeiro slot livre da aba certa. Apple, Potato, Red Herb e Fly Wing são **Item**; todas as cartas são **Card**.

## Primeiro equipamento do Novice

Junto com a Novice Knife, o Weapon Maintainer entrega (`NOVICE_GEAR` em `core/equipment.py`):

| Item | Slot | Bônus |
|---|---|---|
| Freshman Hat (só Novice) | Head | nenhum; aparece no sprite |
| Cotton Shirt | Body | +1 Defense |
| Sandals | Shoes | +1 Flee |
| Hood | Robe (slot `garment`) | +1 Magic Defense |

Cada peça é entregue uma só vez, na bolsa (o jogador a equipa); vale 0z e não pode ser vendida nem destruída. Os bônus (`BONUSES`) entram nos valores derivados e aparecem no Profile como `(+1)`.

**Itens de cabeça no sprite:** basta pôr as sheets em `assets/sprites/characters/<male|female>/headgear/<id do item>_<male|female>/`; equipado no slot Head, o item passa a ser desenhado sobre a cabeça.

Na janela de detalhes do item os bônus aparecem num bloco **Bonus**, separado da descrição (`item.bonus`, vindo de `BONUSES`).

Todo item novo (quest, classe ou drop) vai para a **bolsa**: nada é equipado sozinho. Quem já tinha os itens equipados continua com eles.
