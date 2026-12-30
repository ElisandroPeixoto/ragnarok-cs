# Diálogos e quests

## Diálogos com NPCs

Clicar num NPC que tem falas faz o personagem andar até ele e abre o diálogo (`dialogs/NpcDialogue.tsx`): a arte do NPC apoiada no fundo da tela e, ao lado, o texto, uma página por vez, com **Back** e **Next** (no teclado, setas esquerda e direita; Esc fecha). No celular o texto fica sobre a parte de baixo da arte.

As falas ficam em `backend/core/dialogues.py`, por (id do mapa, nome do NPC):

| Campo | O que é |
|---|---|
| `art` | a arte, em `assets/npcs/art/` (PNG ou WebP com fundo transparente) |
| `pages` | as páginas da primeira conversa; `{name}` vira o nome do personagem |
| `quest` | a quest que começa ao chegar ao fim (botão **Accept**) |
| `again` | o que o NPC diz depois que a quest começou |

Fechar antes da última página não inicia a quest. O servidor só responde por um NPC do mapa em que o personagem está.

Nas falas, o texto entre `**` aparece destacado (nomes de NPCs).

Hoje a **Hostess**, o **Trainer** e o **Weapon Maintainer** da Novice Academy 1F têm diálogo. A **Chambermaid** também, com as opções **Talk** e **Sleep (50z)** (`docs/personagens.md`). O **Sailor** (Novice Island e Izlude) também: ao clicar, a arte aparece com as opções **Talk** (as falas, sem quest) e **Travel** (os destinos do porto).

**Ícones sobre o nome:** quem tem quest para dar ou em andamento mostra o `!`/`?`; os demais NPCs com alguma interação (diálogo, venda ou viagem) mostram as reticências animadas (`assets/effects/emotion_icons/dots_sheet.png`). NPC sem interação não tem ícone.

A quest tem etapas (`steps` em `core/quests.py`). A Hostess a inicia; no fim do diálogo do Trainer ela avança para a etapa 2, **falar com o Weapon Maintainer**. No fim do diálogo dele o jogador recebe a **Novice Knife** (uma só vez, mesmo se refizer a quest) e a quest vai para a etapa 3, **voltar ao Trainer**. Sem a quest, o Trainer manda falar com a Hostess.

## Quests

Ficam em `backend/core/quests.py`; as de cada personagem, em `characters.quests` (id → `{map, pinned}`: o mapa onde foi recebida e se está fixada). Vêm no personagem, em `quest_log`.

| id | Nome | Quem dá | O que pede |
|---|---|---|---|
| `first_steps` | First Steps | Hostess (Novice Academy 1F) | ir até o Trainer, no Pulpit, e voltar à Hostess depois do treino |

A aba **Quests** (`/quests`) mostra nome, "In progress", quem deu e o mapa. Clicar abre os detalhes, com:

- **Pin / Unpin:** fixa a quest; o nome das fixadas aparece no lado esquerdo da tela do mapa, abaixo do título (e do minimapa); clicar nele abre os mesmos detalhes num pop-up, sem sair do mapa.
- **Passo, objetivo e local:** os detalhes mostram o passo atual ("1 of 2", contado a partir de `steps`), o objetivo (`objective`, só texto) e o mapa onde cumpri-lo (`where`), em `core/quests.py`.
- **Fixar:** uma quest nova já entra fixada no mapa; dá para desafixar nos detalhes.
- **Give up:** pede confirmação e remove a quest. Para tê-la de novo é preciso falar com o NPC, que repete o diálogo completo.

Ainda não há objetivos acompanhados pelo jogo, conclusão nem recompensa; o treinamento em si com o Trainer ainda não foi criado. A Hostess também apresenta o descanso da Chambermaid (50z, HP cheio), as frutas do Academy Vendor e as armas do Weapon Maintainer, que ainda não existem no jogo.

## Ícone no mapa

À esquerda do nome do NPC (`assets/effects/quest_icons/`): **!** quando ele tem uma quest para dar; **?** quando há quest em andamento, tanto em quem deu quanto em quem ela manda procurar (`target` em `core/quests.py`). Vem no personagem, em `quest_marks` (NPCs do mapa atual).

## API

| Rota | O que faz |
|---|---|
| `POST /api/v1/characters/{id}/dialogue` `{npc}` | devolve `{npc, art, pages, quest}` |
| `POST /api/v1/characters/{id}/dialogue/finish` `{npc}` | fim do diálogo: inicia a quest ou avança a etapa (uma vez) e devolve `{started, updated, received, character}` |
| `PUT /api/v1/characters/{id}/quests/{quest_id}` `{pinned}` | fixa ou solta; devolve o personagem |
| `DELETE /api/v1/characters/{id}/quests/{quest_id}` | desiste; devolve o personagem |
