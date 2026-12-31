# Painel de gerenciamento

O painel de gerenciamento (`management/`) é uma aplicação web em React (Vite) para o administrador do jogo ver e alterar os dados do backend sem mexer no código. Ele roda no navegador, em `http://localhost:5173`, e grava direto no banco do jogo (`backend/ragnarokcs.db`) pela API de administração.

## Como rodar

Na raiz do projeto:

```powershell
.\scripts\management.ps1
```

Há três scripts na pasta `scripts/`:

| Script | O que faz |
|---|---|
| `scripts/game.ps1` | Roda o jogo e deixa o painel de gerenciamento rodando também |
| `scripts/management.ps1` | Roda só o painel |
| `scripts/application.ps1` | Roda só o jogo |

O `management.ps1`:

1. Sobe o backend na porta 8001, numa janela separada. Se ele já estiver no ar, reaproveita.
2. Na primeira vez, roda `npm install` em `management/`. Precisa do Node.js instalado.
3. Roda o painel (`npm run dev`) e abre o navegador. Com `-NoBrowser`, não abre o navegador.

Fechar o painel (Ctrl+C) também derruba o backend que o script subiu.

Sem o script: suba o backend (`cd backend && python main.py`) e, em `management/`, rode `npm install` uma vez e depois `npm run dev`.

## O que dá para fazer

A tela tem duas colunas: à esquerda, o menu principal, com um ícone simples e a contagem de cada página; à direita, maior, o conteúdo da página escolhida. Nesse conteúdo, a lista vem em cima e o painel de detalhes do que foi selecionado vem embaixo, com as seções lado a lado quando há espaço. Selecionar algo na lista rola a tela até os detalhes, se eles estiverem fora da vista. Os campos alterados só são gravados no **Save**, e o **Discard** desfaz as mudanças. Um aviso no canto da tela confirma o salvamento ou mostra o erro do backend.

| Página | Lista | O que se edita |
|---|---|---|
| **Characters** | todos os personagens, com busca por nome ou classe | nome, classe, mapa atual, level, zeny, HP (o Max HP é derivado de nível e VIT, não se edita) |
| **Monsters** | cards com o monstro animado (clip `idle_sw`) | sprite sheet, **modo de combate**, level, EXP base, Max HP, Max AP, Max MP, **os valores de combate** (HP Regen, ASPD, Attack, Long Range e Magic Attack, Defense, Magic Defense, redução de Cast Time, Critical Chance, Hit e Flee) e a **lista de drops, com a chance de cada item neste monstro** |
| **Classes** | os jobs, com o personagem animado (`stand_s`) | sprite sheet, Max AP, Max MP e avatar da batalha. Há o Novice e as classes de primeira classe (Swordman, Mage, Archer, Acolyte, Merchant, Thief, Gunslinger, Ninja, Taekwon Kid e Super Novice), que também podem ser escolhidas para um personagem na página Characters |
| **Items & Drops** | grade de slots, como o inventário, com a taxa padrão de cada item; abas iguais às do inventário do jogo (All, Equips, Item, Misc, Card, com a contagem de cada uma), busca por nome e ordenação (nome A–Z/Z–A, taxa de drop, mais dropado, tipo) | **taxa de drop padrão**, nome, tipo e descrição; mostra quais monstros dropam o item e com que chance |
| **Maps** | cards com a imagem de cada mapa | nome, faixa de nível, zona, descrição, **imagem do mapa da cidade e do fundo**; e, em cada **rota** (saída) do mapa, o **tempo de caminhada** (0 = acesso instantâneo), a direção e a posição do marcador |
| **Export seed** | — | gera um `seed_data.py` novo com os dados atuais do banco, para copiar ou baixar (veja abaixo) |

Detalhes:

- **Classes novas**: vêm de `backend/core/classes.py`; o seed as grava e o backend cria, ao subir, as que faltarem no banco. Por enquanto só o Swordman tem skills próprias ([Skills](skills.md)); as outras têm o Basic Attack, e nenhuma tem arma própria: um personagem que deixa de ser Novice não pode usar a Novice Knife e, sem arma, não consegue caçar.
- **Level do personagem**: o nível sai da EXP total ([Progressão de level](progressao-de-level.md)), então mudar o level põe a EXP no início daquele nível. Os pontos de atributo acompanham o level (3 por nível acima do 1): subir o level dá os pontos livres a mais; baixar para um level que não comporta os pontos já gastos devolve todos os atributos a 1. A ficha mostra os pontos livres e, antes de salvar, como eles vão ficar. O HP nunca fica acima do Max HP.
- **Contas**: o jogo ainda não tem contas. Por enquanto a página Characters lista todos os personagens.
- **Export seed**: depois de ajustar os dados no painel, a página gera um `seed_data.py` novo a partir do banco. Só as tabelas de dados (`SKILLS`, `JOBS`, `ITEMS`, `MONSTERS` e `MAPS`) são reescritas: skills, classes, itens, monstros (com os drops e a chance de cada um), mapas (imagens, lugares e rotas com o tempo de caminhada, NPCs, monstros do mapa e conexões). O resto do arquivo atual (o código que preenche o banco, os laços auxiliares e os comentários acima de cada tabela) é mantido, e os comentários escritos *dentro* das tabelas se perdem. Um drop com a taxa igual à padrão do item sai só como o id do item. Nada é gravado no jogo: o resultado vai para a tela (copiar ou baixar) e quem decide é você, substituindo `backend/seed_data.py` (guarde uma cópia do antigo) e rodando o seed. Sem isso, rodar o seed de novo desfaz as edições do painel.
- **Modos de combate**: são os comportamentos de `backend/core/battle_engine.py` (`BEHAVIORS`). **Approach and attack** (`approach_and_attack`) anda até o inimigo mais próximo e ataca quando alcança. **Attack only** (`attack_every_turn`) não se move e ataca quem estiver no alcance. **Move and attack** (`move_and_attack`) anda para um tile aleatório a cada turno e, depois de atacado, revida contra quem o atacou quando essa pessoa está ao alcance. **Passive** (`passive`) não faz nada. Em batalha, atacar um monstro faz os outros da mesma espécie (menos os passivos) passarem a **Approach and attack** ([Combate](sistema-de-combate.md)). A lista vem de `AI_MODES`, em `backend/api/v1/endpoints/admin.py`, e um modo novo precisa existir nos dois lugares.
- **Drops**: a lista de itens que o monstro dropa fica no monstro, e **cada monstro tem a própria chance (%) para cada item**: o mesmo item pode ser raro em um monstro e comum em outro. Ao adicionar um drop, a chance começa na **taxa padrão** do item (página Items) ([Inventário](inventario.md#drops)).
- **Maps**: as rotas (saídas desenhadas no mapa da cidade) têm direção e posição; a viagem é imediata quando o personagem chega à saída.
- **Sprite sheets**: qual sheet um monstro ou uma classe usa se escolhe nas páginas Monsters e Classes, com prévia animada. O painel não envia nem edita sheets: elas são geradas com `tools/ro_to_sheet.py` direto em `assets/sprites/` (ver [Sprites e animação](sprites-e-animacao.md)).

## Atenção: o seed desfaz as edições

`seed_data.py` regrava, a cada execução, os monstros, as classes, os itens, os drops, os mapas e as rotas com os valores do próprio script. Rodar o seed depois de editar algo no painel **volta** esses dados ao que está no seed. Os personagens não são afetados, a não ser pelos ajustes de sempre (nível pela EXP, nome do mapa).

## Senha

O painel abre numa tela de login. A senha vem da variável de ambiente `ADMIN_PASSWORD` do backend:

- **Desenvolvimento**: no arquivo `backend/.env` (ignorado pelo git; crie-o com a linha `ADMIN_PASSWORD=sua-senha`). Depois de mudar, reinicie o backend.
- **Produção**: variável `ADMIN_PASSWORD` no Environment do serviço no Render (ver [Deploy](deploy.md)).

Sem a variável, a API de administração recusa tudo (503) e o painel não abre. O navegador guarda a senha só na aba aberta (`sessionStorage`); **Sign out** a apaga. Cada tentativa errada demora 1 segundo, mas não há bloqueio por tentativas: use uma senha longa.

## API de administração

Rotas em `backend/api/v1/endpoints/admin.py`, com o prefixo `/api/v1/admin`. Todas exigem a **senha** do painel (ver [Senha](#senha)).

| Método | Rota | O que faz |
|---|---|---|
| GET | `/options` | modos de combate, tipos de item, classes, mapas, zonas, imagens de mapa e de fundo e as sheets que existem no disco (para os selects) |
| GET | `/characters` | lista os personagens (`CharacterSchemaResponse`) |
| PATCH | `/characters/{id}` | altera só os campos enviados; `level` põe a EXP no início do nível |
| GET | `/monsters` | monstros com `drops` (`[{item_id, drop_rate}]`) |
| PATCH | `/monsters/{id}` | `sheet`, `ai`, `level`, `base_exp`, `max_hp`, `max_ap`, os valores de combate (`attack`, `defense`, `hit`, `flee`…); `drops` (`[{item_id, drop_rate}]`, 0 a 100) substitui a lista inteira |
| GET / PATCH | `/jobs`, `/jobs/{name}` | `sheet`, `avatar`, `max_ap` |
| GET / PATCH | `/items`, `/items/{id}` | `name`, `type`, `description`, `drop_rate` (0 a 100, a taxa padrão); a resposta traz `dropped_by` (`[{monster, drop_rate}]`) |
| GET | `/maps` | mapas com imagens, zona, monstros e as `routes` (saídas) |
| PATCH | `/maps/{id}` | `name`, `level_range`, `zone`, `about`, `town_image`, `background_image` (arquivos que existem em `assets/maps/`); renomear atualiza o nome do mapa nos personagens que estão nele |
| GET | `/export/seed` | texto de um `seed_data.py` novo com os dados atuais do banco (`core/seed_export.py`); não grava nada em disco |
| PATCH | `/maps/{id}/routes/{place_id}` | `direction`, `x`, `y` |
| GET | `/sprites` | cada sheet do disco com o JSON dela |

Valores inválidos voltam com **422** e uma mensagem: classe, mapa ou sheet que não existe, modo de combate desconhecido, item de drop desconhecido, nome de sheet inválido, arquivo que não é PNG ou JSON sem `frame_w`, `frame_h`, `anchor_x`, `anchor_y` ou `clips`.

O backend também serve a pasta `assets/` em `/assets/...`. É assim que o painel mostra ícones, sprites e imagens de coleção.

## Como o painel é feito

| Arquivo | Papel |
|---|---|
| `management/vite.config.js` | servidor na porta 5173; repassa `/api` e `/assets` para o backend (8001), então não precisa de CORS |
| `management/src/api.js` | chamadas à API de administração e `assetUrl` |
| `management/src/App.jsx` | carrega tudo, menu lateral com as contagens, avisos de salvamento |
| `management/src/pages/` | uma página por seção (Characters, Monsters, Classes, Items, Maps, Export) |
| `management/src/components/Window.jsx` | a "janela" no estilo do jogo: cabeçalho com ícone, título e subtítulo, corpo e rodapé |
| `management/src/components/Icons.jsx` | ícones de linha em SVG do menu e das janelas (pessoas, monstro, escudo, caixa, imagem, engrenagem) |
| `management/src/components/SpritePreview.jsx` | toca um clip da sheet com CSS (`background-position`) no fps do clip |
| `management/src/components/Fields.jsx` | campos em linhas "rótulo … valor", barra Save/Discard e `changedFields` (o PATCH leva só o que mudou) |
| `management/src/styles.css` | tema claro, inspirado na janela de inventário e de detalhes do item do cliente do jogo |

Dependências: só `react`, `react-dom`, `vite` e `@vitejs/plugin-react`, com versões fixas no `package.json`. `node_modules/` e `dist/` ficam fora do git.
