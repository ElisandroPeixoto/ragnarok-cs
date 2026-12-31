# Atributos e dinâmica de combate

Como os seis atributos base viram os valores de combate, e como eles funcionam em turnos. As fórmulas estão em `backend/core/attributes.py`; o combate, em `backend/core/battle_engine.py`.

## Atributos base e pontos

STR (Strength), AGI (Agility), VIT (Vitality), INT (Intelligence), DEX (Dexterity) e LUK (Luck).

- Cada um começa em **1** e vai até **99**.
- Cada nível ganho dá **3 pontos** (`3 × (nível − 1)`; 294 no nível 99). No nível 1 não há pontos.
- Os pontos livres não são gravados: saem do nível menos o que já foi gasto.

### No Profile

O card **Attributes** tem uma linha por atributo, com setas (`< 12 >`):

1. As setas mudam um rascunho. **Apply** grava (`PUT /api/v1/characters/{id}/attributes`).
2. Sem o modo de edição, a seta esquerda só desfaz o que ainda não foi aplicado.
3. **Edit** libera tirar pontos já aplicados, até o mínimo 1, para redistribuir. É grátis e sem limite. **Cancel** descarta o rascunho.

Salvar atributos abandona uma caçada em aberto, que ainda usaria os números antigos. Se o nível for reduzido pelo painel e os pontos gastos passarem do total, todos voltam a 1.

## Quem influencia o quê

●● = efeito principal, ● = secundário

| Derivado          | STR | AGI | VIT | INT | DEX | LUK |
| ----------------- | :-: | :-: | :-: | :-: | :-: | :-: |
| Max HP            |     |     | ●●  |     |     |     |
| HP Regen          |     |     | ●●  |     |     |     |
| ASPD              |     | ●●  |     |     |  ●  |     |
| Defense           |     |  ●  | ●●  |     |     |     |
| Magic Defense     |     |     |  ●  | ●●  |  ●  |     |
| Attack            | ●●  |     |     |     |  ●  |  ●  |
| Long Range Attack |  ●  |     |     |     | ●●  |  ●  |
| Magic Attack      |     |     |     | ●●  |  ●  |  ●  |
| Cast Time         |     |     |     |  ●  | ●●  |     |
| Critical Chance   |     |     |     |     |     | ●●  |
| Hit               |     |     |     |     | ●●  |  ●  |
| Flee              |     | ●●  |     |     |     |  ●  |

## Fórmulas

`Lv` é o nível. As divisões arredondam para baixo.

| Derivado | Fórmula |
|---|---|
| Max HP | `(40 + 10×Lv) × (1 + VIT/100)` |
| HP Regen (sentado, a cada 5 s) | `2 + VIT/5 + MaxHP/200` |
| ASPD | `AGI + DEX/4` |
| Attack | `9 + Lv/4 + STR + (STR/10)² + DEX/5 + LUK/5` |
| Long Range Attack | `9 + Lv/4 + DEX + (DEX/10)² + STR/5 + LUK/5` |
| Magic Attack | `9 + Lv/4 + INT + (INT/7)² + DEX/5 + LUK/5` |
| Defense | `VIT + AGI/5 + Lv/4` |
| Magic Defense | `INT + VIT/5 + DEX/5 + Lv/4` |
| Redução do Cast Time | `(2×DEX + INT) / 300`, até 100% |
| Critical Chance | `1 + LUK×0,3` (%) |
| Hit | `Lv + DEX + LUK/5` |
| Flee | `Lv + AGI + LUK/5` |

Equipamentos, armas e classes ainda não somam nada a esses valores.

## Na batalha

### Acerto, crítico e dano

1. **Crítico**: `chance = Critical do atacante − LUK do alvo × 0,1`. Um crítico sempre acerta e causa ×1,5.
2. **Acerto**: `85 + Hit do atacante − Flee do alvo`, entre 5% e 95%.
3. **Dano**: `Attack × dano% da skill × variação (±5%) × 100/(100 + Defense do alvo)`, arredondado para o inteiro mais próximo, mínimo 1.

No tabuleiro, um erro mostra **Miss** e um crítico mostra o número com **!**.

### AP, MP e ASPD

- **MP (Move Points)** pagam o movimento: **1 MP por tile**. Voltam cheios a cada turno e **não acumulam**. O valor é da classe (`max_mp`, editável no painel): Mage 2; Novice, Swordman, Acolyte, Merchant e Super Novice 3; Archer, Gunslinger e Taekwon Kid 4; Thief e Ninja 5. Cada monstro tem o seu: Pupa 0; Poring, Wilow e Fabre 2; Lunatic e Picky 3.
- **AP (Action Points)** pagam só ataques e skills. **Basic Attack** custa **2 AP**.
- O **AP base** do herói é o AP da classe (4) **+1 a cada 10 níveis** (`base_ap` em `core/attributes.py`: nível 10 = 5, nível 20 = 6... nível 99 = 13). Ele aparece no Status do Profile ("Base AP", ao lado do "MP") e é o AP que o herói ganha a cada turno da batalha. Os monstros têm o próprio AP base (`max_ap`, 3 por padrão).
- **O AP não gasto passa para o turno seguinte, até 2** (`AP_CARRY`): o máximo é o AP base + 2.
- **AP azul (do ASPD)**: no começo de cada turno o ASPD é somado a uma **carga**; a cada 50 de carga o herói ganha **1 AP azul**, e o resto fica guardado (ASPD 25 = 1 a cada dois turnos; ASPD 100 = 2 por turno). Ele fica separado do AP principal e **só paga o Basic Attack**, para a AGI não render magias; é gasto primeiro. Acumula junto com o principal, dentro do mesmo teto: o principal entra antes, e o que não couber se perde. Na batalha, a barra do herói mostra o principal em amarelo, o azul em azul e, embaixo, a carga.
- Os **monstros não acumulam**: começam cada turno com o AP base mais o do ASPD.

### Ataque pelas costas e pelo lado

Um golpe ou magia que não vem de frente causa mais dano: **+10% pelo lado** e **+25% por trás** (`attack_angle` e `ANGLE_BONUS` em `core/battle_engine.py`), para heróis e monstros. A frente é para onde a unidade está virada: a direção do último passo ou ataque. Quem é atacado e sobrevive vira para o atacante, mesmo que o golpe erre; assim o segundo golpe em sequência já pega de frente. Nas diagonais exatas vale frente ou costas, a que estiver mais perto. Fire Wall e veneno não têm bônus. O log mostra "(side attack)" ou "(back attack)".

### Monstros

Não têm os seis atributos: cada valor de combate é definido por monstro no painel de gerenciamento (ou no `seed_data.py`). O LUK conta como 1. Valores iniciais:

| Monstro | Max HP | Attack | Defense | Hit | Flee | Critical | ASPD |
|---|---|---|---|---|---|---|---|
| Poring | 50 | 4 | 1 | 2 | 2 | 1.3% | 1 |
| Lunatic | 45 | 4 | 1 | 3 | 6 | 2% | 6 |
| Wilow | 55 | 5 | 5 | 3 | 1 | 1% | 0 |
| Fabre | 65 | 6 | 3 | 4 | 3 | 1.3% | 2 |
| Pupa | 80 | 1 | 10 | 2 | 0 | 0% | 0 |
| Picky | 60 | 6 | 2 | 4 | 6 | 2% | 5 |

Magic Attack, Magic Defense, Long Range Attack, redução de Cast Time e HP Regen também podem ser editados, mas ainda não têm efeito na batalha.

## Descanso

Sentado, o personagem recupera o HP Regen (base **2 HP**) a cada **5 segundos**. Ver [Personagens](personagens.md).

## Ainda não usado

- **Magic Attack, Magic Defense, Long Range Attack e Cast Time** já são calculados e mostrados no Profile, mas não há skill que os use. A regra combinada para o Cast Time: a conjuração custa AP, pode continuar no turno seguinte, é interrompida por dano e não aceita o AP extra do ASPD.
- A penalidade de Flee por estar cercado (a partir do terceiro inimigo adjacente) não foi aplicada.
