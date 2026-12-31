# Efeitos de skills

Uma pasta por skill, com o nome da skill em minúsculas e `_` no lugar de espaços e hífens (`Magnum Break` → `magnum_break`). Cada efeito é um som e/ou uma animação, e o nome do arquivo diz onde e quando ele toca. Todos são opcionais:

| Nome | Onde | Quando |
|---|---|---|
| `<skill>_cast` | em quem usa a skill | assim que ela é usada |
| `<skill>_hit` | no alvo (em cada um, nas skills em área) | quando o golpe acerta (não toca no erro) |
| `<skill>` | em quem recebe a skill | quando o golpe chega, acertando ou não (nas magias, já começa na conjuração); na hora, em buffs e debuffs |
| `<skill>_fly` | de quem usa até o alvo | projétil (Fire Ball) |
| `<skill>_path` | no chão, de quem usa até o alvo | rastro (Frost Diver) |
| `<skill>_loop` | no tile ou na unidade | enquanto a parede existir (Fire Wall, Safety Wall) |

```
assets/effects/skills/<skill>/
    <nome>.wav          som
    <nome>.json         efeito visual (precisa da sheet)
    <nome>_sheet.png    os frames, lado a lado
```

Para uma skill nova, basta criar a pasta: o jogo procura pelo nome (`frontend/src/lib/skillEffects.ts`).

## JSON do efeito visual

| Campo | O que é |
|---|---|
| `src` | caminho da sheet dentro de `assets/` |
| `frame_w`, `frame_h` | tamanho de cada frame |
| `cols`, `rows` | grade da sheet |
| `anchor_x`, `anchor_y` | ponto do frame que fica nos **pés** da unidade em que o efeito toca |
| `clips.play` | `row`, `frames`, `fps` e `loop` (os efeitos tocam uma vez) |
| `impact` (opcional) | segundos da conjuração até o golpe: o número de dano e o `_hit` esperam por ele |
| `tween` (opcional) | para uma imagem parada: `duration` em segundos, `scale` e `alpha` `[início, fim]`, aplicados a partir do centro do frame |

As animações aparecem por cima dos sprites.

| Skill | Sons | Visual |
|---|---|---|
| Bash | `_cast` e `_hit` | `_cast` no herói e `_hit` no alvo |
| Magnum Break | `_cast` | explosão `_cast` em volta do herói |
| Provoke | sim | animação de 37 frames no alvo |
| Endure | sim | o símbolo cresce e some sobre o herói |
| Magias do Mage | sim | raios/rajadas sobre o alvo; projétil, rastro de gelo e paredes conforme a tabela acima |
| Skills do Acolyte | a maioria | sobre quem recebe (cura, buffs) ou o alvo (Holy Light) |
| Double Strafe | sim | brilho `_cast`, flecha `_fly` e impacto `_hit` |
| Arrow Shower | sim | chuva de flechas e impacto em cada alvo |
| Improve Concentration, Detoxify, Steal, Envenom | sim | animação sobre a unidade |
| Double Attack | `_hit` | — |

Para `_fly`, o JSON pode dizer `fly_frame` (o frame que voa) e `head_x` (a ponta, a partir da esquerda do frame).
