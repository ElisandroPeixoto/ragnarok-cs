# Efeitos sonoros

Pasta dos efeitos sonoros do jogo (servida em `/assets/effects/sounds/`). Use apenas áudios próprios, gerados para o projeto ou com licença que permita o uso (ex.: CC0); anote aqui a origem de cada arquivo.

## Pastas e nomes dos arquivos

Uma pasta por dono do som: `hero/` e uma por monstro (`poring/`, `lunatic/`...). Ex.: `poring/poring_die.wav`.

- Ataque do personagem: `hero_attack.wav`
- Monstros: `<monstro>_attack.wav`, `<monstro>_damage.wav`, `<monstro>_die.wav`, com `<monstro>` igual à pasta do sprite em `assets/sprites/monsters/` (`poring`, `lunatic`, `wilow`, `fabre`, `pupa`, `picky`).

## Quando tocam

Na tela de batalha (`frontend/src/lib/sound.ts`, chamado por `useBattle.ts`): `_move` a cada tile que a unidade anda (3 tiles, 3 vezes), `_attack` quando ela ataca, `_damage` quando é atingida e `_die` quando morre. O personagem usa o prefixo `hero`. Um arquivo que não existe fica mudo. O botão de alto-falante no canto do tabuleiro liga e desliga o som, e a escolha fica salva no navegador (`rcs_sound`).
