# Diálogos e quests

## Diálogos com NPCs

Clicar num NPC que tem falas faz o personagem andar até ele e abre o diálogo (`dialogs/NpcDialogue.tsx`): a arte do NPC apoiada no fundo da tela e, ao lado, o texto, uma página por vez, com **Back** e **Next** (no teclado, setas esquerda e direita; Esc fecha). No celular o texto fica sobre a parte de baixo da arte.

As falas ficam em `backend/core/dialogues.py`, por (id do mapa, nome do NPC):

| Campo | O que é |
|---|---|
| `art` | a arte, em `assets/npcs/art/` (PNG ou WebP com fundo transparente) |
| `pages` | as páginas da primeira conversa; `{name}` vira o nome do personagem |
| `idle` | (NPCs com quest) o que o NPC diz quando não há nada de quest a fazer: a primeira entrada cuja condição vale |

As falas das quests ficam em `SCRIPT`: (quest, `offer`) para entregar a quest e (quest, etapa) com `ready` (encerra a etapa) e `waiting` (objetivo ainda não cumprido). Ao chegar ao fim, o botão é **Accept** (quest nova) ou **Complete** (encerra a etapa).

Fechar antes da última página não inicia a quest. O servidor só responde por um NPC do mapa em que o personagem está.

Nas falas, o texto entre `**` aparece destacado (nomes de NPCs).

Hoje a **Hostess**, o **Trainer** e o **Weapon Maintainer** da Novice Academy 1F têm diálogo. A **Chambermaid** também, com as opções **Talk** e **Sleep (50z)** (`docs/personagens.md`). O **Sailor** (Novice Island e Izlude) também: ao clicar, a arte aparece com as opções **Talk** (as falas, sem quest) e **Travel** (os destinos do porto).

**Ícones sobre o nome:** quem tem quest para dar ou em andamento mostra o `!`/`?`; os demais NPCs com alguma interação (diálogo, venda ou viagem) mostram as reticências animadas (`assets/effects/emotion_icons/dots_sheet.png`). NPC sem interação não tem ícone.

## Quests

Ficam em `backend/core/quests.py`; as de cada personagem, em `characters.quests` (id → `{map, pinned, step, kills, sold, done}`). Vêm no personagem, em `quest_log`, com os contadores da etapa (`goals`) e se ela está pronta (`ready`). Cada quest só é oferecida depois que a anterior (`requires`) é concluída.

### A trilha do Novice

| Quest (id) | Quem dá | Etapas | Recompensa |
|---|---|---|---|
| First Steps (`first_steps`) | Hostess | 1. falar com o Trainer (Academy 1F) · 2. falar com o Weapon Maintainer, que entrega a faca e o equipamento · 3. voltar ao Trainer · 4. falar com o Trainer no Training Field, que explica o combate | 30 EXP |
| Hunting and Gathering (`hunting`) | Trainer (Training Field) | 1. 10 Porings e 5 Jellopies · 2. 5 Fabres · 3. 10 Wilows e 5 Trunks · 4. 5 Pickies, sempre entregando ao Trainer | — |
| Buying and Selling (`trade`) | Trainer (Training Field) | vender ao Academy Vendor até somar 500z em vendas; conclui sozinha na venda que alcança o valor, e o zeny fica com o personagem | — |
| Graduation (`graduation`) | Hostess | chegar ao nível 10 e falar com a Hostess; quem já está no nível 10 ao pedir conclui na hora | — |

- **Caça:** só contam os monstros de caçadas vencidas, durante a etapa que os pede, para o personagem líder.
- **Coleta:** vale o que está na bolsa; na entrega, o Trainer retira exatamente a quantidade pedida (o que sobrar fica com o jogador).
- **Vendas:** conta o zeny ganho em vendas durante a quest, não o que o personagem já tinha.

A aba **Quests** (`/quests`) tem os filtros **In Progress** e **Completed** (com a quantidade de cada) e mostra nome, situação, quem deu e o mapa (as concluídas têm a borda e a situação em verde). Clicar abre os detalhes (quest concluída não tem Pin nem Give up), com:

- **Pin / Unpin:** fixa a quest; o nome das fixadas aparece no lado esquerdo da tela do mapa, abaixo do título (e do minimapa); clicar nele abre os mesmos detalhes num pop-up, sem sair do mapa.
- **Passo, objetivo e local:** os detalhes mostram o passo atual ("1 of 2", contado a partir de `steps`), o objetivo (`objective`, só texto) e o mapa onde cumpri-lo (`where`), em `core/quests.py`.
- **Fixar:** uma quest nova já entra fixada no mapa; dá para desafixar nos detalhes.
- **Contadores:** quanto já foi caçado, coletado ou vendido na etapa.
- **Give up:** pede confirmação e remove a quest, com o que ela já contou. Para tê-la de novo é preciso falar com o NPC, que repete o diálogo completo.

O Academy Vendor ainda não vende as frutas que a Hostess menciona.

## Ícone no mapa

À esquerda do nome do NPC (`assets/effects/quest_icons/`): **!** quando ele tem uma quest para dar; **?** quando há quest em andamento, tanto em quem deu quanto em quem encerra a etapa (`target` em `core/quests.py`). Vem no personagem, em `quest_marks` (NPCs do mapa atual).

## API

| Rota | O que faz |
|---|---|
| `POST /api/v1/characters/{id}/dialogue` `{npc}` | devolve `{npc, art, pages, quest, action}` |
| `POST /api/v1/characters/{id}/dialogue/finish` `{npc}` | fim do diálogo: inicia a quest ou encerra a etapa (uma vez) e devolve `{started, updated, completed, received, exp, level_up, character}` |
| `PUT /api/v1/characters/{id}/quests/{quest_id}` `{pinned}` | fixa ou solta; devolve o personagem |
| `DELETE /api/v1/characters/{id}/quests/{quest_id}` | desiste; devolve o personagem |
