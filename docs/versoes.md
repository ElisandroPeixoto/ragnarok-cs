# Histórico de versões

A versão do jogo fica em `frontend/package.json` (`version`) e aparece na página inicial e no rodapé do menu lateral.

## Como numerar

`MAIOR.MENOR.CORREÇÃO` ([versionamento semântico](https://semver.org/lang/pt-BR/)). Enquanto o jogo estiver em `0.x`:

- **MENOR** (`0.1.0` → `0.2.0`): funcionalidade nova ou mudança de regra.
- **CORREÇÃO** (`0.1.0` → `0.1.1`): só correções e ajustes pequenos.
- `1.0.0` marca a primeira versão considerada completa.

## Como lançar uma versão

1. Em `frontend/`, rode `npm version <nova versão> --no-git-tag-version` (atualiza `package.json` e `package-lock.json`).
2. Acrescente a entrada abaixo, a mais nova primeiro, com a data.
3. Faça o commit e marque-o com a tag `v<nova versão>`.

## 0.2.2 (2026-12-12)

### Jogo
- O Novice começa com a **Novice Knife** equipada (0z, exclusiva do Novice, não pode ser vendida nem destruída); Novices antigos a recebem quando o backend sobe.
- Caçar exige uma arma equipada: sem ela o botão **Hunt** fica desabilitado, com o aviso "No weapon equipped".
- **Efeitos sonoros** na batalha: ataque, dano, morte e passos (um por tile) dos monstros, e o golpe e o acerto da arma do herói.
- **Música de fundo** nas telas iniciais e nos mapas ([Músicas](musicas.md)).
- Novo **Settings** no menu lateral: tema, sons e música.
- Os arquivos de áudio não fazem parte do repositório: sem eles em `assets/`, o jogo fica em silêncio.

### Correções
- O fim de uma batalha falhava (sem a tela de resultado) quando um monstro morto já tinha saído do tabuleiro.
- O histórico de batalhas não salvava a lista de monstros.

## 0.2.1 (2026-12-11)

### Jogo
- **Histórico de batalhas**: a opção "Battle History" do menu mostra as últimas 10 caçadas (vitória, derrota ou Leave) com números, dano por monstro, itens e o log ([Histórico de batalhas](historico-de-batalhas.md)).
- Subir de nível **enche o HP** do personagem.
- **AP base** no Status do Profile: o AP da classe, mais 1 a cada 10 níveis; é o AP com que o herói começa cada turno ([Atributos](atributos.md)).
- Botão **Details** nos monstros de "Monsters nearby", com HP, AP base, ataque, defesa, acerto, esquiva etc.
- Sprites de todos os jobs de primeira classe (masculinos e femininos); as pastas dos jobs femininos ganham o sufixo `_female`.
- O card de skill do Profile não mostra mais "Dmg".

### Backend
- Nova tabela `battle_records`, criada sozinha quando o backend sobe (`create_all` no `lifespan`): bancos existentes e o deploy não precisam de migração manual.
- Novo endpoint `GET /characters/{id}/battles`; os monstros do mapa trazem `details`.

## 0.1.1 (2026-12-09)

- Correção: o backend não iniciava sobre um banco anterior à 0.1.0 (a atualização gravava em uma coluna antes de criá-la).

## 0.1.0 (2026-12-09)

Primeira versão numerada. Reúne o que o jogo já tem:

### Jogo
- Criação e seleção de personagens.
- Mapas com rótulos, zoom, viagem entre mapas, NPCs (venda de itens e navio).
- Batalha por turnos em tabuleiro isométrico, decidida no servidor, com AP, IA dos monstros, EXP, nível, drops e penalidade de morte.
- Seis atributos (STR, AGI, VIT, INT, DEX, LUK) com distribuição de pontos no Profile e valores derivados: HP, ataque, defesa, acerto, esquiva, crítico, ASPD etc. ([Atributos](atributos.md)).
- Skill Basic Attack, com detalhes no Profile.
- Inventário com abas e equipamentos; descanso sentado para recuperar HP.
- Temas claro e escuro; layout para celular.

### Gerenciamento
- Edição de personagens, monstros (incluindo valores de combate e drops), classes, itens e mapas.
- Exportação do `seed_data.py`.
