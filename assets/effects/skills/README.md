# Efeitos de skills

Uma pasta por skill, com o nome da skill em minúsculas e `_` no lugar de espaços e hífens (`Magnum Break` → `magnum_break`). Os dois arquivos são opcionais:

```
assets/effects/skills/<skill>/
    <skill>.wav          som, tocado quando a skill é usada
    <skill>.json         efeito visual (precisa da sheet)
    <skill>_sheet.png    os frames, lado a lado
```

Para uma skill nova, basta criar a pasta: o jogo procura pelo nome (`frontend/src/lib/skillEffects.ts`).

## JSON do efeito visual

| Campo | O que é |
|---|---|
| `src` | caminho da sheet dentro de `assets/` |
| `frame_w`, `frame_h` | tamanho de cada frame |
| `cols`, `rows` | grade da sheet |
| `anchor_x`, `anchor_y` | ponto do frame que fica nos **pés** da unidade que recebe a skill |
| `clips.play` | `row`, `frames`, `fps` e `loop` (os efeitos tocam uma vez) |
| `tween` (opcional) | para uma imagem parada: `duration` em segundos, `scale` e `alpha` `[início, fim]`, aplicados a partir do centro do frame |

O efeito aparece em quem recebe a skill (no próprio herói, nas skills usadas em si), por cima dos sprites.

| Skill | Som | Visual |
|---|---|---|
| Bash | sim | não |
| Magnum Break | sim (uma vez, mesmo acertando vários) | não |
| Provoke | sim | animação de 37 frames no alvo |
| Endure | sim | o símbolo cresce e some sobre o herói |
