# Skills

Cada classe tem uma lista de skills (`job_skills`, na ordem das teclas Q/W/E/R/T). O banco guarda o custo de AP, o dano (% do Attack), o alcance, o ícone (`assets/skills/`) e a descrição; **o que a skill faz** está em `backend/core/skills.py`, pelo nome. Um nome que não está lá é um ataque comum em um inimigo.

## Swordman

| Skill | Tipo | AP | O que faz |
|---|---|---|---|
| Bash | ataque | 3 | 200% do Attack em um inimigo no tile ao lado |
| Magnum Break | área | 3 | 150% do Attack em todos os inimigos nos 8 tiles em volta |
| Provoke | efeito no inimigo | 2 | alcance 4; por 3 rodadas o monstro vai atrás do herói (mesmo os passivos), bate 10% mais forte e recebe 20% mais dano |
| Endure | efeito em si | 2 | +25 de Defense por 3 rodadas |
| Sword Mastery | passiva | — | +10 de Attack com espada de uma mão ou adaga equipada |
| Two-Handed Sword Mastery | passiva | — | +10 de Attack com item do tipo `Two-Handed Sword` |
| Increase HP Recovery | passiva | — | sentado, recupera +5 de HP e +1% do HP máximo a cada 5 s |

O Swordman também mantém o Basic Attack. Ele recebe a **Basic Sword** ([Inventário](inventario.md)). Ainda não há espada de duas mãos, então a Two-Handed Sword Mastery não tem efeito por enquanto.

## Efeitos

Sons e animações ficam em `assets/effects/skills/<skill>/` ([formato](../assets/effects/skills/README.md)).

## Como se usa na batalha

- Ataque e efeito em inimigo: escolha a skill e clique no monstro.
- Área e efeito em si (Magnum Break, Endure): escolha a skill e clique em um dos tiles destacados (ou no próprio herói).
- Os efeitos ativos aparecem no card da unidade. Usar de novo reinicia as 3 rodadas; não acumula.
- Passivas não aparecem na batalha: entram nos valores do personagem (Status do Profile). A lista completa está em Skills, no Profile.

Ao subir, o backend cria as skills que faltarem e as liga à classe (`core/classes.py`); o que já existe no banco não é alterado.
