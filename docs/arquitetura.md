# Arquitetura geral

## Estrutura de pastas

```
ragnarok-cs/
├── backend/                 API FastAPI
│   ├── main.py              cria o app FastAPI e sobe o uvicorn na porta 8001
│   ├── seed_data.py         cria as tabelas e insere os dados do jogo (idempotente)
│   ├── core/                configuração, engine do banco, dependência de sessão
│   ├── models/              modelos SQLAlchemy (tabelas)
│   ├── schemas/             modelos Pydantic (formato das respostas/requisições)
│   └── api/v1/              roteadores e endpoints
├── frontend/                app React + TypeScript (Vite)
│   ├── src/main.tsx, App.tsx   entrada e rotas
│   ├── src/pages/           telas (Start, CharSelection, CharCreation, Profile, MapPage, Inventory, battle/)
│   ├── src/components/      UI, Layout, SheetSprite, TownMap, RequireCharacter
│   ├── src/dialogs/         resultado da batalha, porto, loja, itens
│   ├── src/api/             client.ts (fetch) e endpoints.ts
│   ├── src/state/           session.tsx (personagem escolhido)
│   ├── src/lib/             formatação, cache de sprite sheets, zoom, lugares
│   └── src/styles/global.css  tema RO e regras responsivas
├── management/              painel de gerenciamento em React (Vite), ver gerenciamento.md
├── assets/                  imagens, fontes, sprite sheets (servidos pelo backend em /assets)
├── tools/                   scripts de conversão de sprites do Ragnarok Online
├── art_source/              arquivos .spr/.act originais (ignorado pelo git)
└── docs/                    esta documentação
```

## Como as partes se encaixam

```mermaid
flowchart LR
    subgraph Frontend [frontend/ - React + TS]
        Pages[pages/*] --> Api[api/endpoints.ts]
        Pages --> Components[components/*]
    end
    subgraph Backend [backend/ - FastAPI]
        Router[api/v1/api.py] --> Endpoints[endpoints/*.py]
        Endpoints --> Core[core/: battle_engine, settlement, travel...]
        Core --> DB[(ragnarokcs.db)]
    end
    Api -- HTTP JSON --> Router
    Pages -. imagens .-> Assets[/assets]
```

- O **frontend não acessa o banco nem calcula regras**: ele exibe e envia ações. Batalha, dano, EXP, drops, viagem e tarifas ficam em `backend/core/`.
- Os **caminhos de imagem** guardados no banco (ex.: `maps/iz_ac01.jpg`) são relativos a `assets/` e o backend os serve em `/assets`.
- Em produção o FastAPI também serve o build do jogo em `/` e do painel em `/manage` (ver [Deploy](deploy.md)).

## Como rodar

As duas aplicações usam imports relativos à própria pasta (`from core.config import ...`, `from services.x import ...`), então cada uma deve ser executada **de dentro da sua pasta**.

```bash
pip install -r requirements.txt
```

```bash
cd backend && python seed_data.py
```

```bash
cd backend && python main.py
```

```bash
cd frontend && npm install && npm run dev
```

Atalho no Windows: `.\scripts\application.ps1` sobe o backend, instala os pacotes na primeira vez e abre `http://localhost:5174`. O jogo funciona no navegador do celular (layout responsivo); em dev, abra `http://<ip-do-pc>:5174` na mesma rede.

Observações:
- Os scripts de `tools/` precisam também de Pillow e numpy (já listados no `requirements.txt`).
- Com o backend no ar, a documentação interativa do FastAPI fica em `http://localhost:8001/docs`.
- O painel de gerenciamento roda com `.\scripts\management.ps1` na raiz: sobe o backend se preciso, instala os pacotes na primeira vez e abre `http://localhost:5173` (ver [Painel de gerenciamento](gerenciamento.md)).

## Configuração do backend

`backend/core/config.py` define:

- **`Settings`** (pydantic-settings, lê `.env`):
  - `DEBUG=True` faz `settings.db_url` usar `DB_URL_DEV` (`sqlite+aiosqlite:///./ragnarokcs.db`); com `DEBUG=False` usa `DB_URL_PROD`, que está vazio.
  - `API_V1_STR = "/api/v1"` é o prefixo de todas as rotas.
  - `algorith` e `acess_token_expire_minutes` existem, mas ainda não são usados (não há autenticação).
- **`DBBaseModel`**: a base declarativa de todos os modelos.

`backend/core/database.py` cria o `engine` assíncrono e a fábrica `Session`. `backend/core/deps.py` expõe `get_session()`, usada pelos endpoints com `Depends(get_session)`.

## Convenções do frontend

- **TypeScript estrito**; tipos da API em `src/types.ts`. Rode `npx tsc --noEmit` antes de commitar.
- **Páginas** em `src/pages/` (carregadas com `React.lazy`), componentes reutilizáveis em `src/components/`. A batalha é um canvas 2D (1100×700 lógicos, escalado por `devicePixelRatio`, 30 fps); o desenho está em `pages/battle/model.ts` e a lógica de chamadas em `useBattle.ts`.
- **Sprites no DOM** usam `SheetSprite` (CSS background + Web Animations API com `steps()`); o JSON do sheet vem de `GET /api/v1/sprites/{name}`.
- **Tema**: visual plano e minimalista (cards com borda fina e um destaque amarelo), com **modo claro e escuro**, todo em `src/styles/global.css` com variáveis CSS. O tema vem de `<html data-theme>`: começa pela preferência do sistema, é trocado pelo botão no menu (ou no canto das telas iniciais) e fica salvo em `localStorage` (`rcs_theme`).
- **Menu**: barra lateral com o card do personagem, itens agrupados e ícones [Material Icons](https://fonts.google.com/icons) (`components/MenuIcon.tsx`, pacote `@material-design-icons/svg`). Aberta a partir de 1000 px; a escolha de recolher fica salva (`rcs_sidebar`).
- **Responsivo**: breakpoints em 1100, 900 e 760 px; abaixo de 760 px a barra lateral some e um botão ao lado do card do personagem a abre em tela cheia. Na batalha, em toque, o primeiro toque mostra o caminho e o segundo anda.
- **Atalhos da batalha**: Q/W/E/R/T escolhem a skill, Espaço encerra o turno.

## Assets

| Pasta em `assets/` | Conteúdo |
|---|---|
| `maps/` | o **mapa da cidade** de cada mapa, direto na pasta (`new_1-2_evt.jpg`, `iz_ac01.jpg`, gerados por `tools/render_ro_map.py`; `clareira.jpg`, `clareira_2.jpg` e `novice_island.jpg`, gerados por `tools/render_scene.py`) |
| `maps/backgrounds/` | as imagens de **fundo da tela do mapa** (escurecidas atrás do conteúdo), como `forest.jpg` |
| `npcs/` | os NPCs dos mapas |
| `items/<id>/`, `objects/` | imagens dos itens; o barco da tela do porto |
| `effects/`, `music/` | efeitos e sons; músicas |
| `characters_badges/` | avatares redondos por job |
| `sprites/characters/<sexo>/{jobs,heads}/`, `sprites/monsters/<nome>/` | sprite sheets (`<nome>_sheet.png` + `<nome>.json`): corpos e cabeças dos personagens, e os monstros |
| `skills/` | ícones das skills |
| `battle_boards/` | fundo do tabuleiro de batalha (`training_clearing.jpg`, desenhado por `tools/render_battle_board.py <pasta clareira> --image ...` com o cenário da Training Clearing) |
| `icons/` | ícone do zeny |
| raiz | `Logo_bg.png`, `background.png`, `Icon.png` |
