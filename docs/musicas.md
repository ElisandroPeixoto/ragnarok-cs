# Músicas

A música de fundo do jogo. Os arquivos ficam em `assets/music/<faixa>.mp3` (servidos em `/assets/music/`) e quem toca é `frontend/src/lib/music.ts`. Use apenas áudios próprios ou com licença que permita o uso, e não commite arquivos sem essa licença: o que não está no repositório não vai para o site publicado, e ali a tela fica em silêncio.

## Qual música toca

| Faixa | Onde toca |
|---|---|
| `01.mp3` | Tela inicial (`/`), seleção de personagens (`/characters`) e criação de personagem (`/characters/new`) |
| `30.mp3` | Novice Academy (`training_grounds`, `_1f`) Training Clearing, Training Clearing 2 e Novice Island |
| `26.mp3` | Izlude (e, quando existirem, os interiores dela: acrescente cada um a `MAP_TRACKS`) |

- As demais telas de jogo (batalha, perfil, inventário, histórico) continuam com a música do mapa onde o personagem está.
- Um mapa que não está em `MAP_TRACKS` (`music.ts`) fica sem música. Ao criar um mapa, acrescente-o ali.
- A música toca em loop; no máximo (100% nas configurações) em volume 0,4, abaixo dos efeitos sonoros. Ao mudar para outro lugar com a mesma faixa, ela não recomeça.
- Os navegadores só deixam a página tocar depois de um clique ou tecla: na primeira visita, a música começa no primeiro toque.

## Configurações

O item **Settings** do menu lateral (e o botão no canto das telas iniciais) abre o pop up com:

| Opção | O que faz | Guardado em (`localStorage`) |
|---|---|---|
| Theme | tema claro ou escuro | `rcs_theme` |
| Sounds | liga ou silencia os efeitos sonoros (o mesmo botão de alto-falante do tabuleiro) | `rcs_sound` |
| Music | liga ou silencia a música | `rcs_music` |
| Sounds volume / Music volume | volume de 0 a 100% de cada um (no iPhone e no iPad o navegador ignora o volume pedido pela página; lá valem os botões do aparelho) | `rcs_sound_volume`, `rcs_music_volume` |
| Map zoom | zoom com que os mapas abrem e para o qual o reset volta: 1×, 1,5×, 2× (padrão), 2,5× ou 3× | `rcs_zoom` |

Os efeitos sonoros estão descritos em `assets/effects/sounds/README.md`.
