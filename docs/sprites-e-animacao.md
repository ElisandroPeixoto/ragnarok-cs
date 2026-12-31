# Sprites e animação

Os personagens e monstros são desenhados a partir de **sprite sheets**: uma imagem PNG com todos os frames em grade, mais um JSON que diz onde está cada animação. As sheets são geradas a partir dos arquivos originais do Ragnarok Online pelos scripts em `tools/`.

## Personagens: corpo e cabeça

```
assets/sprites/characters/<male|female>/jobs/<pasta>/<classe>_<sexo>.json  (+ <classe>_<sexo>_sheet.png)
assets/sprites/characters/<male|female>/heads/<n>_<sexo>/<n>_<sexo>.json   (+ <n>_<sexo>_sheet.png)
```

- **Caminhada reta** (`walk_n`, `walk_s`, `walk_e`, `walk_w`, direções na tela): usada no mapa quando o passo vai exatamente para cima, baixo ou para os lados. Todos os corpos e cabeças têm; uma sheet sem esses clips usa a diagonal mais próxima. Depois de adicionar uma classe ou cabeça (com os arquivos do RO em `jobs/` e `heads/`), rode:

  ```bash
  python tools/add_straight_walk.py "C:/Users/<você>/Documents/Sprites Ragnarok"
  ```

  O script pula as sheets que já têm os clips e não altera os frames antigos.
- O corpo já traz a arma. Corpo e cabeça têm os **mesmos clips e frames**: os de combate, `stand_s` (parado de frente) e `sit_s` (sentado de frente).
- As duas sheets são posicionadas pelos **pés** (`anchor_x`/`anchor_y`); o `head_offset` de cada clip do corpo (um `[x, y]` por frame) é um ajuste fino da cabeça.
- O cliente (`frontend/src/lib/characterSheet.ts`) desenha cada frame do corpo com a cabeça por cima **uma única vez**, num canvas, e usa o resultado como uma sheet comum. Telas e batalha animam um sprite só.
- A criação oferece as pastas de cabeça com o nome `<n>_<sexo>`; outras (ex.: `doram_1_female`, `13_male_alt`) ficam de fora.
- O `src` escrito no JSON é ignorado: o backend usa o PNG que está ao lado do arquivo, com a data dele no endereço (`?v=…`), para o navegador não usar uma imagem antiga com a descrição nova. Como o backend guarda as descrições em memória, reinicie-o depois de mudar uma sheet.
- O painel mostra a classe com o corpo masculino e a cabeça 1; um personagem, com o sexo e a cabeça dele.

## Pipeline de conversão

> `tools/ro_to_sheet.py` gera os **monstros** (e sheets únicas com corpo, cabeça e arma juntos). Ele ainda não gera o formato separado de corpo e cabeça dos personagens.

```
art_source/<nome>.spr + .act   ──tools/ro_to_sheet.py──►   assets/sprites/<grupo>/<nome>/<nome>_sheet.png
(corpo, cabeça, arma)                                       assets/sprites/<grupo>/<nome>/<nome>.json
```

`art_source/` é ignorado pelo git; os arquivos originais ficam só na máquina de quem gera as sheets. Os scripts precisam de **Pillow** e **numpy**.

### `tools/spr_to_frames.py`: leitura dos formatos do RO

- `read_spr(path)`: lê o `.spr` (versões até 2.1, com frames indexados com paleta e RGBA, e RLE de zeros na v2.1).
- `read_act(path)`: lê o `.act`, cuja estrutura é ações → motions → layers (posição, sprite, espelhamento, escala, cor) mais os anchors.
- `STAND_FRONT_ACTION`: índice da pose parada de frente (tipo 0, direção 0/sul).
- Também funciona como script, para salvar os frames crus em PNG (`--stand` salva só a pose parada):

```bash
python tools/spr_to_frames.py art_source/novice.spr art_source/novice/stand --stand
```

### `tools/ro_to_sheet.py`: montagem da sheet

No RO, corpo, cabeça e arma são arquivos separados, juntados em tempo real pelo cliente. O script faz o mesmo: posiciona cada peça usando os anchors do `.act` (posição = anchor do corpo − anchor da peça) e monta cada frame num canvas único, com os pés sempre no mesmo ponto.

```bash
python tools/ro_to_sheet.py art_source/novice novice --head art_source/novice_head --weapon art_source/weapon --preview preview.png
```

```bash
python tools/ro_to_sheet.py art_source/poring poring --kind monster
```

Passe sempre `--kind monster` para monstros: no `auto`, Poring e Lunatic saem com layout errado.

O Wilow foi gerado com `--min-alpha 0.95`. Na morte dele, o `.act` amplia folhas translúcidas até ~8×; com o padrão 0,5 o frame passa de 550×400 e a sheet fica com ~97 milhões de pixels, pesada demais para o navegador.

Constantes que controlam o resultado:

| Constante | Papel |
|---|---|
| `CLIP_TYPES` | qual tipo de ação do RO vira cada clip (`idle`, `walk`, `attack`, `hurt`, `dead`, `stand`); jogadores e monstros têm layouts diferentes |
| `ARMED_TYPES` | para jogador armado, usa standby (4) e attack2 (10), as únicas ações que desenham a arma |
| `DIRECTIONS` | quais direções do RO viram `se`, `sw`, `nw`, `ne` |
| `CLIP_DIRECTIONS` | `stand` só existe de frente (`s`) |
| `CLIP_RULES` | `loop`, `hold_last` e `fps` de cada clip (`dead` segura o último frame; `stand` roda a 0,5 fps) |
| `DRAW_ORDER` | ordem de pintura das peças (corpo, cabeça, arma) |
| `SNAP_GAP`, `SNAP_MAX_SHIFT` | encaixe automático da arma na mão (desligável com `--no-snap`) |
| `MIN_ALPHA` | ignora layers com alpha abaixo de 0,5 (ajustável com `--min-alpha`) |

Outras opções úteis: `--kind auto|player|monster` (o padrão `auto` trata como monstro um `.act` com até 48 ações), `--idle`/`--attack` para forçar o tipo de ação de um clip, `--out` para mudar a pasta de saída.

## Formato do JSON

Exemplo resumido:

```json
{
  "src": "sprites/characters/novice/novice_sheet.png",
  "frame_w": 110, "frame_h": 106,
  "cols": 9, "rows": 21,
  "anchor_x": 55, "anchor_y": 81,
  "clips": {
    "idle_se": { "row": 0, "frames": 6, "fps": 10.0, "loop": true, "box": [22, 2, 59, 89] },
    "dead_se": { "row": 16, "frames": 1, "fps": 10.0, "loop": false, "hold_last": true, "box": [17, 47, 65, 53] },
    "stand_s": { "row": 20, "frames": 3, "fps": 0.5, "loop": true, "box": [37, 1, 36, 91] }
  }
}
```

| Campo | Significado |
|---|---|
| `src` | caminho da imagem, relativo a `assets/` |
| `frame_w`, `frame_h` | tamanho de cada frame (todos iguais) |
| `cols`, `rows` | tamanho da grade da sheet |
| `anchor_x`, `anchor_y` | posição dos **pés** dentro do frame; é o ponto colocado no centro do tile |
| `clips` | chave `<anim>_<direção>`. Cada clip ocupa uma **linha** (`row`) e tem `frames`, `fps`, `loop`, `hold_last` opcional e `box` opcional (`[x, y, w, h]` da área efetivamente desenhada, usada para recortar e ampliar) |

Clips gerados:
- **Combate** (jogadores e monstros): `idle`, `walk`, `attack`, `hurt`, `dead` × `se`, `sw`, `nw`, `ne`.
- **Fora de combate** (só jogadores): `stand_s`, parado de frente com a cabeça virando, como no GIF da seleção de personagem do RO.

Sheets existentes: o corpo `novice` (masculino e feminino), 32 cabeças de cada sexo e os monstros `poring`, `lunatic`, `wilow`, `fabre`, `pupa` e `picky` (20 clips cada; `pupa` e `picky` vieram de um atlas do `ro2sheet` e foram convertidos para a grade das demais, com o original em `art_source/ro2sheet_<nome>/`).

## Como o jogo usa as sheets

- **Servidor**: `GET /api/v1/sprites/{name}` devolve o JSON do sheet (`backend/core/sprites.py`, `get_sheet` com `lru_cache`). O estado da batalha já traz os JSONs dos sprites em uso (`state.sheets`).
- **Cliente**: `src/lib/sheets.ts` guarda os JSONs e as imagens em cache (`useSheet`, `loadImage`).
- **Batalha** (canvas, `pages/battle/model.ts`): o frame é **calculado** pelo clip da unidade e pelo relógio (`performance.now()`): `<anim>_<facing>`, com queda para `idle_<facing>` e depois para o primeiro clip; clipes em loop dão a volta, `hold_last` para no último frame e os demais voltam ao idle. O desenho usa o `box` do clip e a `anchor` (pés) alinhada ao tile, mais `offset_x`/`offset_y`. `imageSmoothingEnabled = false` mantém o pixel art nítido.
- **Fora da batalha** (DOM, `components/SheetSprite.tsx`): `SheetSprite` recorta o clip por CSS background e anima com a Web Animations API (`steps()`), sem re-render por frame. `MonsterSprite` repete `idle_sw`; `JobSprite` usa `stand_s` (seleção, criação, perfil); o mapa usa também `walk_se` e `sit_s`; `HeadAvatar` mostra o rosto. A escala dos personagens vem sempre de `stand_s`, para quem está sentado não parecer maior.
- O personagem vindo da API já traz `sheet` (`<corpo>+<cabeça>`) e `head`.

## Adicionando um personagem ou monstro novo

1. Coloque os `.spr`/`.act` em `art_source/`.
2. Rode `tools/ro_to_sheet.py` (com `--preview` para conferir a grade).
3. Confira o resultado em `assets/sprites/monsters/<nome>/`. Classe nova: ponha `<classe>_male` e `<classe>_female` nas pastas `jobs/`.
4. Monstro: preencha `sheet` e os dados de batalha em `MONSTERS` no `backend/seed_data.py`. Job: preencha `sheet` (sem o sexo, ex.: `novice`) em `JOBS` do seed.
5. Se o sprite parecer deslocado no tile, ajuste `offset_x`/`offset_y` no seed.

## Parado na direção em que andou

No mapa, o personagem parado usa `stand_<direção>` (`stand_se`, `stand_sw`, `stand_nw`, `stand_ne`, `stand_n`, `stand_e`, `stand_w`; `stand_s` para o sul), um quadro da ação parada do RO, e guarda a direção no navegador junto com a posição. Essas fileiras são geradas por `tools/add_stand_poses.py "<pasta das sprites>"` para corpos, cabeças e headgear; rode-o de novo ao adicionar uma classe, cabeça ou item de cabeça (depois de `add_straight_walk.py`).
