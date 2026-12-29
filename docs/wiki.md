# Wiki

A aba **Wiki** (`/wiki`, `pages/Wiki.tsx`) reúne informações do jogo. Por enquanto, as classes.

Escolhida uma classe, a tela mostra o texto dela, um personagem masculino e um feminino (cabeça sorteada a cada vez que a Wiki é carregada) e as skills, com ícone, custo de AP, alcance e descrição. Classes sem skills próprias mostram só o Basic Attack e um aviso.

## Dados

`GET /api/v1/game/wiki` (`backend/core/wiki.py`). Os textos das classes ficam em `CLASSES`; sprites e skills vêm das tabelas do código (`core/classes.py`, `core/skills.py`), então valores alterados no painel de gerenciamento não aparecem aqui.
