# Sistema de combate

O combate é **por turnos, num tabuleiro isométrico 10×10** e roda **inteiro no servidor** (`backend/core/battle_engine.py`). O frontend só desenha o estado, anima os eventos e envia as ações do herói (ver [Endpoints](endpoints-backend.md#batalhas-apiv1endpointsbattlespy)).

## Grupos de monstros no mapa

Os monstros aparecem no mapa em **grupos**, como no Dofus (`backend/core/spots.py`):

- Cada mapa de caça tem de **3 a 6 grupos**, em lugares sorteados (longe de NPCs, saídas e do ponto de chegada).
- Cada grupo tem de **1 a 4 monstros**, sorteados pela chance (`spawn_rate`) de cada um no mapa, mais **1 por companheiro** do [grupo](party.md) que possa lutar. O que aparece é o que se enfrenta.
- Os monstros passeiam perto do lugar do grupo. Clicar em qualquer um deles seleciona o grupo e mostra o botão **Hunt** sobre ele.
- Vencendo, o grupo some e outro pode surgir. Perdendo ou saindo da batalha, ele continua lá.
- **Cada vez que um personagem chega ao mapa** (a pé ou de barco), os grupos são sorteados de novo. Ir para a batalha ou abrir um menu não muda nada.
- Os grupos ficam na memória do servidor: reiniciar o backend sorteia outros.
- O ícone **Info**, no canto do mapa, lista os monstros do mapa com a chance e os detalhes.

## Do botão Hunt até a tela

```mermaid
sequenceDiagram
    participant M as MapPage (Hunt)
    participant B as Backend /battles
    participant P as BattlePage
    M->>B: POST {character_id, map_id, spot_id}
    B-->>M: {events: [], state}
    M->>P: navigate /battle/{id}
    P->>B: GET /battles/{id} (ao recarregar a página)
    P->>B: move / attack / end-turn / timeout
    B-->>P: {events, state}
```

- A batalha é identificada por `id`; recarregar `/battle/{id}` recupera o estado (`GET`). Batalha inexistente ou expirada volta para o mapa.
- O cliente anima os `events` (andar a 0,35 s por tile, golpe, pausa de 0,7 s entre ações dos monstros) com o log aparecendo junto, e depois **adota o `state` do servidor** como verdade.

## Regras (servidor)

- **Unidades**: dicts com `name`, `team`, `level`, `sheet`, `avatar`, `ai`, `hp`/`max_hp`, `ap`/`max_ap`, `mp`/`max_mp`, `skills`, `col`, `row`, `facing`. O herói é `hero`; os monstros, `monster_1`, `monster_2`…
- **HP do herói**: começa com o HP atual do personagem (0 impede a caçada) e é gravado no banco sempre que ele leva dano. Para recuperar, o personagem senta ([Personagens](personagens.md#hp-e-descanso-backendcorerestpy)).
- **Posições iniciais**: herói na coluna 0; monstros nas colunas 7–9; linha sorteada, sem repetir tile.
- **Ordem**: o herói joga primeiro em cada rodada, depois os monstros vivos; `begin_round` remove os mortos.
- **Movimento** (`find_path`, `reachable_tiles`, `can_move`, `perform_move`): 1 MP (ver [AP e MP](atributos.md#ap-mp-e-aspd)) por tile do menor caminho em 4 direções (BFS), contornando tiles bloqueados e unidades vivas.
- **Ataque** (`can_attack`, `attack_tiles`, `perform_attack`): alvo na mesma linha ou coluna, dentro do `range` da skill, com AP suficiente. Skills de área e de efeito estão em [Skills](skills.md). O dano da skill é um percentual do Attack; acerto, crítico, defesa, AP extra do ASPD e o bônus por atacar [pelo lado ou pelas costas](atributos.md#ataque-pelas-costas-e-pelo-lado) seguem [Atributos](atributos.md). O HP que realmente sai é o que conta nos relatórios.
- **IA** (`_run_enemies`): `passive`, `attack_every_turn`, `approach_and_attack`, `move_and_attack` (mantenha em sincronia com `AI_MODES` do painel). Quando um monstro é atacado (mesmo que o golpe erre), os **outros da mesma espécie** que não são passivos passam a `approach_and_attack` até o fim da batalha; as outras espécies não mudam. Parede de fogo e veneno não contam como ataque.
- **Relógio**: 30 s por turno (`TURN_DURATION`) mais a duração da animação; `timeout` só é aceito depois do prazo (+1,5 s de tolerância) e encerra o turno do herói.
- **Fim**: vitória = todos os monstros mortos; derrota = herói com 0 HP. `winner` fica no estado e o cliente chama `finish`.

## Cliente: `frontend/src/pages/battle/`

- `useBattle.ts`: estado da tela, chamadas à API, fila de animação dos eventos, relógio, atalhos (Q/W/E/R/T = skills 1–5, Espaço = Turn End; ignorados quando o foco está num campo de texto).
- `model.ts`: desenho do canvas (1100×700 lógicos, escalado por `devicePixelRatio` e largura CSS, 30 fps): tabuleiro isométrico, sprites pelo clip e tempo, números de dano, realce dos tiles de `reachable` e `attack_tiles`.
- `BattleBoard.tsx`, `Panels.tsx` (turno, skills, unidades, log), `BattlePage.tsx`. O cronômetro é um componente próprio para não redesenhar o tabuleiro a cada segundo.
- **Toque**: o primeiro toque num tile mostra o caminho; o segundo anda. Com mouse, o hover mostra o caminho e o clique anda.
- **Responsivo**: abaixo de 760 px a barra lateral some, o tabuleiro ocupa a largura da tela e os painéis descem em coluna.
- A tela não tem imagem atrás dos painéis, só a cor do tema.
- **Desenho do tabuleiro** (`BattleBoard.tsx`): sobre a imagem do cenário, escurecida nas bordas, o piso é uma plataforma de grama sobre terra, com tiles opacos em dois tons de verde. No turno do jogador ficam pintados de amarelo os tiles aonde ele pode andar (o caminho até o tile sob o mouse, em azul); com uma skill escolhida, o alcance em vermelho (azul nas skills usadas em si). Cada unidade viva tem uma base azul (personagem) ou laranja (monstro).

## Fim da batalha

- Com `winner`, depois de a animação final terminar, o cliente chama `POST /battles/{id}/finish` e volta ao mapa com o resultado (`dialogs/BattleResultDialog.tsx`): **"Victory!"** (dourado) ou **"Defeat"** (vermelho), dano causado a cada monstro, dano recebido, EXP, novo nível e itens dropados.
- **Vitória** paga a EXP de todos os monstros mortos e sorteia os drops (`core/settlement.py`); **derrota** tira 20% da EXP do nível atual (sem perder nível); **Leave** (`DELETE`) não paga nem cobra EXP.
- O HP fica como terminou o combate (derrota = 0); o zeny não muda.
