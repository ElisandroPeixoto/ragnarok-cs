# Arquitetura geral

## Estrutura de pastas

```
ragnarok-cs/
├── backend/                 API FastAPI
│   ├── main.py              cria o app FastAPI e sobe o uvicorn na porta 8001
│   ├── seed_data.py         cria as tabelas e insere os dados do jogo (idempotente)
│   ├── create_tables.py     só cria as tabelas, sem dados
│   ├── core/                configuração, engine do banco, dependência de sessão
│   ├── models/              modelos SQLAlchemy (tabelas)
│   ├── schemas/             modelos Pydantic (formato das respostas/requisições)
│   └── api/v1/              roteadores e endpoints
├── frontend/                app Flet
│   ├── main.py              cria a janela e o roteador
│   ├── routes.py            lista de rotas (uma por tela, mais uma por mapa)
│   ├── config.py            ASSETS_DIR (pasta assets/ na raiz)
│   ├── themes.py            todas as cores da interface
│   ├── pages/               telas completas (uma por rota)
│   ├── components/          peças reutilizáveis (cards, painéis, tabuleiro…)
│   └── services/            chamadas HTTP, estado da sessão, lógica da batalha
├── management/              painel de gerenciamento em React (Vite), ver gerenciamento.md
├── assets/                  imagens, fontes, sprite sheets (servidos pelo Flet e, em /assets, pelo backend)
├── tools/                   scripts de conversão de sprites do Ragnarok Online
├── art_source/              arquivos .spr/.act originais (ignorado pelo git)
└── docs/                    esta documentação
```

## Como as partes se encaixam

```mermaid
flowchart LR
    subgraph Frontend [frontend/ - Flet]
        Pages[pages/*] --> Components[components/*]
        Pages --> Services[services/*]
        Services --> ApiClient[api_client.ApiClient]
    end
    subgraph Backend [backend/ - FastAPI]
        Router[api/v1/api.py] --> Endpoints[endpoints/*.py]
        Endpoints --> Models[models/*]
        Models --> DB[(ragnarokcs.db)]
    end
    ApiClient -- HTTP JSON :8001 --> Router
    Pages -. assets relativos .-> Assets[assets]
```

- O **frontend não acessa o banco**. Tudo passa pela API.
- O **backend não conhece telas**: só devolve dados no formato que o frontend consome.
- Os **caminhos de imagem** guardados no banco (ex.: `maps/training_field_1.jpg`) são relativos à pasta `assets/`. O Flet serve essa pasta porque `frontend/main.py` passa `assets_dir=ASSETS_DIR` para `ft.run`.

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
cd frontend && python main.py
```

**A ordem importa.** O backend precisa estar no ar antes do frontend. Na importação, `frontend/routes.py` chama `MapService.get_map_ids_sync()` para registrar uma rota `/map/<map_id>` por mapa. Se a API estiver fora do ar, essa chamada devolve `[]` sem avisar, e nenhuma tela de mapa existe.

Observações:
- `requirements.txt` está em UTF-16 (o pip lê normalmente).
- Os scripts de `tools/` precisam também de Pillow e numpy, que não estão no `requirements.txt`.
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

- **Páginas** (`pages/`) são componentes `@ft.component` que usam hooks (`ft.use_state`, `ft.use_effect`). Chamadas assíncronas rodam com `ft.context.page.run_task(...)`.
- **Componentes** (`components/`) são, em geral, funções simples que devolvem controles Flet. Alguns também são `@ft.component` porque têm estado próprio (`battle_board`, `job_sprite`).
- **Cores** ficam todas em `themes.py` (ex.: `BUTTON_PRIMARY`, `CARD_BG`, `TITLE_TEXT`). As páginas importam como `import themes as t`.
- **Tema e fonte**: tema **claro** inspirado nas janelas do Ragnarok Online: moldura azul-marinho, barra de título azul brilhante com texto branco em negrito, corpo azul-claro em degradê, botões acinzentados com bisel, texto azul-escuro e dourado `#C8942A` para AP/vitória/Hunt. As janelas são feitas por `components/ro_window.py` (`ro_window`, `title_bar`, `bevel_decoration`) e usadas nas seções do mapa, no cabeçalho, no perfil e no inventário; os painéis de combate usam a mesma moldura e o mesmo degradê. Todas as cores ficam em `frontend/themes.py` (botões coloridos usam texto `BUTTON_TEXT`, branco). A fonte é `themes.FONT` (Segoe UI, a do sistema), definida em `frontend/main.py`.
- **Navegação**: `ft.context.page.navigate(rota)`. Os helpers de mapa e batalha ficam em `services/map_router_manager.py`.

## Assets

| Pasta em `assets/` | Conteúdo |
|---|---|
| `maps/` | o **mapa da cidade** de cada mapa, direto na pasta (`academy_port.jpg`, `academy_square.jpg`, `academy_lighthouse.jpg`, `training_field_1.jpg`, `training_field_2.jpg`, `training_field_3.jpg`: a imagem 4:3 com os marcadores e o zoom; também é a miniatura do mapa no perfil) |
| `maps/backgrounds/` | as imagens de **fundo da tela do mapa** (escurecidas atrás do conteúdo), como `forest.jpg` |
| `monsters/`, `npcs/`, `places/` | ícones dos cards da tela de mapa |
| `characters_badges/` | avatares redondos por job |
| `sprites/characters/<nome>/`, `sprites/monsters/<nome>/` | sprite sheets de personagens e de monstros, geradas por `tools/ro_to_sheet.py` (`<nome>_sheet.png` + `<nome>.json`) |
| `skills/` | ícones das skills |
| `battle_boards/` | fundo do tabuleiro de batalha |
| `icons/` | ícones da barra lateral |
| `fonts/` | fonte Cinzel |
| raiz | `Logo_bg.png`, `background.png`, `Icon.png` |
