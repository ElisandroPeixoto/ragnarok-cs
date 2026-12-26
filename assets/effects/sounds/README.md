# Efeitos sonoros

Pasta dos efeitos sonoros do jogo (servida em `/assets/effects/sounds/`). Use apenas áudios próprios, gerados para o projeto ou com licença que permita o uso (ex.: CC0); anote aqui a origem de cada arquivo.

## Pastas e nomes dos arquivos

Uma pasta por dono do som: `hero/` e uma por monstro (`poring/`, `lunatic/`...). Ex.: `poring/poring_die.wav`.

- Ataque do personagem: `hero_attack.wav`
- Monstros: `<monstro>_attack.wav`, `<monstro>_damage.wav`, `<monstro>_die.wav`, com `<monstro>` igual à pasta do sprite em `assets/sprites/monsters/` (`poring`, `lunatic`, `wilow`, `fabre`, `pupa`, `picky`).

## Armas do personagem

O ataque do herói usa o tipo da arma equipada (`dagger`): `hero/_attack_<arma>.wav` ao desferir o golpe e `hero/_hit_<arma>.wav` quando ele acerta (junto do número de dano; um erro não toca o `_hit`).

## Quando tocam

Na tela de batalha (`frontend/src/lib/sound.ts`, chamado por `useBattle.ts`): `_move` a cada tile que a unidade anda (3 tiles, 3 vezes), `_attack` quando ela ataca, `_damage` quando é atingida e `_die` quando morre. O personagem usa o prefixo `hero` para `_damage`, `_die` e `_move`. Um arquivo que não existe fica mudo e nem é pedido ao servidor: o jogo monta a lista dos arquivos de `assets/effects/` quando o Vite inicia (`frontend/vite.config.ts`), então **depois de adicionar um som ou efeito, reinicie o `game.ps1`** (em produção, o próximo build já o inclui). O botão de alto-falante no canto do tabuleiro liga e desliga o som, e a escolha fica salva no navegador (`rcs_sound`).
