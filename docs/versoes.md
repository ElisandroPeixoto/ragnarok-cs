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

## 0.3.2 (2026-12-31)

### Combate
- **MP (Move Points)**: andar gasta MP, que volta cheio a cada turno; o valor muda por classe e por monstro (editável no painel).
- **AP** só para ataques e skills: 4 por turno (+1 a cada 10 níveis), com até 2 passando para o turno seguinte.
- Atacar **pelo lado** dá +10% de dano e **por trás**, +25%.
- Os grupos de monstros no mapa têm de **1 a 4** (mais 1 por companheiro).
- O MP aparece em verde na batalha.

### Mundo
- **Passantes** andam, sentam e conversam com os NPCs nos mapas; alguns usam o Freshman Hat, e há mais Novices perto da Hostess e do Trainer.
- O **nome do jogador** aparece sobre o personagem, e os **companheiros** seguem o líder pelo mapa.

### Interface
- O botão **Create** fica em destaque na criação de personagem.

## 0.3.1 (2026-12-31)

- **Duplo clique** num item equipado o desequipa; num item da bolsa, troca pelo que está vestido.
- Atacar um monstro faz os outros da **mesma espécie** virem para cima (os passivos não mudam).

## 0.3.0 (2026-12-31)

### Personagem
- **Skills do Acolyte, do Archer e do Thief**, com efeitos e sons; o arco atira a distância. As três classes ganham uma arma inicial (Basic Mace, Basic Bow e Basic Dagger).
- A skill Increase SP Recovery do Mage foi removida.
- **Duplo clique** (ou dois toques) num item do inventário o equipa.
- Novo slot **Robe** no inventário, onde o Novice usa o Hood; os itens novos vão para a bolsa.

### Quests
- A linha do Novice continua: caça e coleta, **Buying and Selling** e **Graduation**.
- Filtros **In Progress** e **Completed**; as concluídas têm borda verde.

### Mundo
- **Novice Academy 2F**, alcançada pelas duas escadas do 1F, com corredor, salas e salão ligados a pé.
- O Sailor manda os novos Novices falar com a Hostess; ao parar, o personagem continua virado para onde andou.

### Interface
- A fonte **Cormorant Garamond** substitui a Cinzel.
- A **Wiki** ganha um menu lateral e o passo a passo das quests.

### Correções
- O seed voltou a rodar, e o **Export seed** do painel passou a funcionar no Postgres.

## 0.2.3 (2026-12-30)

### Mundo
- Os mapas agora são **percorridos a pé** (clique ou setas), com câmera opcional seguindo o personagem, portais entre os mapas e viagem sem tempo de espera.
- Mapas novos: **Novice Island** (onde os personagens começam), **Novice Academy 1F**, **Training Field 1 e 2** e **Izlude**, alcançada de barco, com minimapa.
- Monstros aparecem em grupos no mapa; **Hunt** inicia a luta contra o grupo clicado.
- **Diálogos com NPCs** e a primeira quest, **First Steps**, com etapas, fixação e desistência; ícones de quest e de interação sobre os nomes.
- O **Sailor** leva a outros portos; a **Chambermaid** oferece uma noite de sono por 50z.

### Personagem
- **Skills** com pontos e níveis, numa aba própria; skills do Swordman e do Mage, com animações.
- **Party**: os outros personagens lutam junto, cada um no seu turno.
- Primeiro equipamento do Novice, entregue pelo Weapon Maintainer, com bônus e o chapéu no sprite. O Novice agora **começa sem arma e sem equipamento**.
- Slots de equipamento: Head, Body, R-Hand, L-Hand, Face, Shoes e dois Accessory.

### Batalha
- O AP não gasto **se acumula** (até 10); o AP extra do ASPD é separado, em azul.
- Barras de HP sobre as cabeças, tabuleiro de grama e melhor layout em celular.

### Interface
- Menus em dourado, fonte **Cinzel** e nova aba **Wiki** com as classes.
- Volume da música e dos sons e zoom padrão dos mapas em **Settings**; música própria de Izlude.
- O SP saiu do jogo.

### Gerenciamento
- Classes de primeiro nível e aumento de level dos personagens.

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
