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

Hoje só a **Hostess** da Novice Academy 1F tem diálogo.

## Quests

Ficam em `backend/core/quests.py`; as de cada personagem, em `characters.quests` (id → situação). A aba **Quests** da sidebar (`/quests`) as lista.

| id | Nome | Quem dá |
|---|---|---|
| `first_steps` | First Steps | Hostess |

Ainda não há objetivos acompanhados pelo jogo, conclusão nem recompensa: a quest fica "In progress".

## API

| Rota | O que faz |
|---|---|
| `POST /api/v1/characters/{id}/dialogue` `{npc}` | devolve `{npc, art, pages, quest}` |
| `POST /api/v1/characters/{id}/dialogue/finish` `{npc}` | fim do diálogo: inicia a quest (uma vez) e devolve `{started}` |
| `GET /api/v1/characters/{id}/quests` | as quests do personagem |
