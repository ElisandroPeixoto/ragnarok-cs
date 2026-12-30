# Criação e seleção de personagens

Este documento cobre o caminho do jogador desde a tela inicial até o perfil do personagem: criar, listar, escolher e exibir.

## Visão geral do fluxo

```mermaid
flowchart LR
    Start["/"] --> Sel["/characters"]
    Sel -->|Create Character| Cre["/characters/new"]
    Cre -->|Create: POST /characters/| Sel
    Sel -->|Start Game| Prof["/profile"]
    Prof -->|Enter| Map["/map/&lt;current_map_id&gt;"]
    Prof -->|menu: Change Character| Sel
```

As telas ficam em `frontend/src/pages/`. O personagem escolhido é guardado por `state/session.tsx` (o id no `localStorage`; toda resposta do servidor substitui a cópia local).

## Criação: `pages/CharCreation.tsx`

- Prévia do personagem com botões para **girar** para a esquerda e a direita: frente (`stand_s`, animada) e os quatro ângulos diagonais (primeiro quadro de `walk_se`, `walk_ne`, `walk_nw`, `walk_sw`).
- **Male / Female**.
- **Cabeça**: as setas passam pelas cabeças do sexo escolhido (32 de cada), com o rosto no meio. A lista vem de `GET /api/v1/game/appearance`, e as cabeças vizinhas são montadas antes, para a troca ser imediata.
- Nome e **Create** → `POST /api/v1/characters/` com `{"name", "gender", "hair"}`. Uma cabeça que não existe é recusada com 422.

Os demais campos usam os padrões do modelo: Novice, level 1, 50/50 de HP, 10 de SP, 0z, em Novice Island.

## Seleção: `pages/CharSelection.tsx`

Grade de personagens com o sprite de cada um, HP do selecionado e os botões Create Character, Delete Character (com confirmação) e Start Game.

## Perfil: `pages/Profile.tsx`

Card do personagem (sprite, sentado quando o personagem está descansando, nome, classe, level, barras de HP e de EXP), lugar atual com o botão **Enter** e os blocos de atributos, status e skills, ainda vazios.

A barra de EXP, amarelo dourado, mostra a EXP cumulativa (`exp`/`exp_next_level`) e enche conforme o avanço no nível atual (ver [Progressão de level](progressao-de-level.md)), e `MAX` no nível 99.

## HP e descanso (`backend/core/rest.py`)

- O HP é **persistente**: o personagem sai do combate com o HP que ficou, inclusive quando usa Leave. Com 0 HP não é possível caçar (409).
- **Sit** (no canto inferior direito do mapa) senta o personagem, que recupera o **HP Regen** (base 2 de HP, ver [Atributos](atributos.md)) **a cada 5 segundos**, até o máximo. **Stand** levanta.
- Viajar, navegar ou começar uma caçada levanta o personagem. Não dá para sentar enquanto ele anda, e sentar abandona uma caçada que tenha ficado aberta.
- O servidor não roda um relógio: guarda o HP e o instante em que o personagem sentou (`sitting_since`) e calcula o HP atual a cada leitura. Por isso a recuperação continua com o jogo fechado. Enquanto o personagem sentado não está com o HP cheio, o cliente o consulta a cada 2 s.

## Menu: `frontend/src/components/Layout.tsx`

Aparece no perfil, no inventário, nos mapas e na batalha: barra lateral de 232 px (64 px recolhida) com o card do personagem (rosto, nome, level, classe e zeny; no celular o zeny aparece no inventário, no comércio e no porto), os grupos **Character**, **World** e **Game**, o botão de tema claro/escuro e o de recolher. Abaixo de 760 px ela some: um botão ao lado do card do personagem a abre em tela cheia e ela fecha ao escolher uma opção. Itens com ação:
- **Profile** → `/profile`
- **Inventory** → `/inventory`
- **Current Map** → `/map/<mapa atual do personagem>`
- **Change Character** → `/characters`

Os itens Quests, World Map, Instances e Wiki ainda **não fazem nada**.

## Aparência do personagem

Um personagem é desenhado com duas sheets, **corpo** (classe + sexo, com a arma) e **cabeça** (número + sexo). A API manda `sheet` no formato `"<corpo>+<cabeça>"` (ex.: `novice_female+7_female`) e `head`, usada para o rosto no menu e no card da batalha. A montagem é descrita em [Sprites e animação](sprites-e-animacao.md).

## O que ainda não existe

- Escolher job na criação (sempre Novice) e trocar de job.
- Trocar sexo ou cabeça depois de criado.
- Validação de nome no backend (vazio, tamanho, duplicado).
- Atributos (STR, AGI…) e SP em uso.

## Dormir na estalagem

A **Chambermaid** (dormitório da Novice Academy 1F) oferece **Talk** ou **Sleep (50z)**. Dormir (`POST /api/v1/characters/{id}/sleep` `{npc}`) cobra 50z, restaura todo o HP e deixa o personagem sentado numa das três camas, sorteada; a tela escurece e volta. Andar (clique ou setas) faz o personagem descer da cama. Sem zeny suficiente, o botão fica desativado. Só o personagem em uso descansa (os companheiros do grupo não).

Preços e camas em `core/inn.py` (pontos do palco do mapa, no meio de cada colchão); o mapa envia `rest_cost` no NPC e `grid.beds`.
