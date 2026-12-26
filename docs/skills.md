# Skills

Cada classe tem uma lista de skills (`job_skills`, na ordem das teclas Q/W/E/R/T). O banco guarda o custo de AP, o dano (% do Attack), o alcance, o ícone (`assets/skills/`) e a descrição; **o que a skill faz** está em `backend/core/skills.py`, pelo nome. Um nome que não está lá é um ataque comum em um inimigo.

## Níveis e pontos

- O personagem ganha **1 ponto de skill por level** acima do 1 (no level 12, 11 pontos). Vale também para quem já existia.
- Cada skill vai de **0 a 10**. No nível 0 ela não aparece na batalha (nem vale, se for passiva). O **Basic Attack** é inato e não usa pontos.
- Os pontos podem ser redistribuídos quando quiser, na tela **Skills** da sidebar (botão Edit). Salvar abandona a caçada em aberto.
- Os níveis ficam em `characters.skill_levels` (nome → nível, só as aprendidas; coluna criada ao subir o backend). `PUT /api/v1/characters/{id}/skills` com `{"levels": {...}}` responde **422** se a skill não for da classe, o nível passar de 10 ou faltarem pontos.

| O que cresce | Nível 1 | Cada nível a mais | Nível 10 |
|---|---|---|---|
| Dano das skills de ataque e magias | o das tabelas abaixo | +10% desse valor | 1,9 × (Bash 380%) |
| Provoke: dano extra recebido pelo monstro | 20% | +2% | 38% |
| Endure: Defense | +25 | +5 | +70 |
| Safety Wall: golpes bloqueados | 2 | +1 a cada 3 níveis | 5 |
| Sword / Two-Handed Sword Mastery: Attack | +10 | +4 | +46 |
| Increase HP Recovery: HP Regen (além de 1% do HP máximo) | +5 | +2 | +23 |
| Increase SP Recovery: parte de um AP extra por turno | 24% | +2 a 3% | 48% |

Custo de AP e alcance não mudam. As fórmulas estão em `core/skills.py` (`damage_at`, `bonus_at`). As tabelas abaixo mostram os valores do **nível 1**.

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

## Mage

As magias usam o **Magic Attack** contra a **Magic Defense** do alvo, nunca erram, não têm crítico e alcançam qualquer tile dentro do alcance (não só em linha reta).

| Skill | Tipo | AP | O que faz |
|---|---|---|---|
| Fire Bolt / Cold Bolt / Lightning Bolt | magia | 3 | 160% em um inimigo, alcance 4 |
| Soul Strike | magia | 3 | 180% em um inimigo, alcance 3 |
| Frost Diver | magia | 3 | 100%, alcance 3; o monstro congela e perde o próximo turno |
| Fire Ball | magia em área | 4 | 130%, alcance 4; atinge o alvo e quem está nos 8 tiles em volta dele |
| Thunderstorm | magia em área | 5 | 120%, alcance 4; atinge o alvo e quem está até 2 tiles dele |
| Fire Wall | magia no chão | 3 | parede de 3 tiles (alcance 3) por 3 rodadas; o monstro que entra leva 80% e para ali |
| Safety Wall | efeito em si | 2 | bloqueia os próximos 2 golpes, por 3 rodadas ou até sair do tile |
| Increase SP Recovery | passiva | — | +1 de AP a cada 4 turnos |

O Mage também mantém o Basic Attack e recebe a **Basic Rod**. Uma parede de fogo não queima o herói nem quem já está dentro dela.

## Efeitos

Sons e animações ficam em `assets/effects/skills/<skill>/` ([formato](../assets/effects/skills/README.md)).

## Como se usa na batalha

- Ataque e efeito em inimigo: escolha a skill e clique no monstro.
- Área e efeito em si (Magnum Break, Endure): escolha a skill e clique em um dos tiles destacados (ou no próprio herói).
- Os efeitos ativos aparecem no card da unidade. Usar de novo reinicia as 3 rodadas; não acumula.
- Fire Wall: escolha a skill e clique em um tile livre destacado.
- Teclas: Q W E R T e depois A S D F G, na ordem da lista.
- Passivas não aparecem na batalha: entram nos valores do personagem (Status do Profile). A lista completa está em Skills, no Profile.

Ao subir, o backend cria as skills que faltarem e as liga à classe (`core/classes.py`); o que já existe no banco não é alterado.
