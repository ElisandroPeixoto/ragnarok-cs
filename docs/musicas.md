# Músicas

A música de fundo do jogo. Os arquivos ficam em `assets/music/<faixa>.mp3` (servidos em `/assets/music/`) e quem toca é `frontend/src/lib/music.ts`. Use apenas áudios próprios ou com licença que permita o uso, e não commite arquivos sem essa licença: o que não está no repositório não vai para o site publicado, e ali a tela fica em silêncio.

## Qual música toca

| Faixa | Onde toca |
|---|---|
| `01.mp3` | Tela inicial (`/`), seleção de personagens (`/characters`) e criação de personagem (`/characters/new`) |
| `30.mp3` | Novice Academy (`academy`), Academy Square (`academy_square`), Port (`academy_port`), Lighthouse (`academy_lighthouse`) e os campos de treino (`training_field_1`, `_2` e `_3`) |

- As demais telas de jogo (batalha, perfil, inventário, histórico) continuam com a música do mapa onde o personagem está.
- Um mapa que não está em `MAP_TRACKS` (`music.ts`) fica sem música. Ao criar um mapa, acrescente-o ali.
- A música toca em loop, em volume 0,4 (abaixo dos efeitos sonoros). Ao mudar para outro lugar com a mesma faixa, ela não recomeça.
- Os navegadores só deixam a página tocar depois de um clique ou tecla: na primeira visita, a música começa no primeiro toque.

## Configurações

O item **Settings** do menu lateral (e o botão no canto das telas iniciais) abre o pop up com:

| Opção | O que faz | Guardado em (`localStorage`) |
|---|---|---|
| Theme | tema claro ou escuro | `rcs_theme` |
| Sounds | liga ou silencia os efeitos sonoros (o mesmo botão de alto-falante do tabuleiro) | `rcs_sound` |
| Music | liga ou silencia a música | `rcs_music` |

Os efeitos sonoros estão descritos em `assets/effects/sounds/README.md`.
