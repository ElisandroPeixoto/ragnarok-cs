# Wiki

A aba **Wiki** (`/wiki`, `pages/Wiki.tsx`) reúne informações do jogo, em seções listadas na lateral (no celular, numa linha): **Classes** e **Quests**. Uma seção nova é uma entrada em `SECTIONS` (`pages/Wiki.tsx`) e o componente dela.

Escolhida uma classe, a tela mostra o texto dela, um personagem masculino e um feminino (cabeça fixa por classe, em `HEADS`) e as skills, com ícone, custo de AP, alcance e descrição. Classes sem skills próprias mostram só o Basic Attack e um aviso.

## Quests

Na ordem em que abrem: quem dá, onde, a quest exigida antes, a recompensa e o passo a passo (objetivo, mapa, explicação e o que a etapa conta). Vêm de `core/quests.py`, então mudam junto com o jogo.

## Dados

`GET /api/v1/game/wiki` (`backend/core/wiki.py`). Os textos das classes ficam em `CLASSES`; sprites e skills vêm das tabelas do código (`core/classes.py`, `core/skills.py`), então valores alterados no painel de gerenciamento não aparecem aqui.
