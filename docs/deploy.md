# Deploy (Render + Supabase)

O jogo roda em **um único serviço web** do Render (`rcs-api`, descrito em `render.yaml`), com o banco no Supabase. O build compila o jogo (`frontend/`) e o painel (`management/`) e o FastAPI serve tudo:

| Caminho            | O que é                                                                           |
| ------------------ | --------------------------------------------------------------------------------- |
| `/`                | O jogo (React, `frontend/dist`; qualquer rota desconhecida cai no `index.html`)   |
| `/manage`          | Painel de gerenciamento (`management/dist`, Vite com `base: "/manage/"` no build) |
| `/api/v1`          | API (jogo e `/admin`)                                                             |
| `/assets`          | Imagens e sprite sheets                                                           |
| `/docs`, `/health` | Documentação da API e health check                                                |

## Assets
- Ficam **no repositório** (`assets/`). O `rcs-api` os serve em `/assets` (jogo e painel). Mudar uma imagem = commit + deploy.
- O disco do Render é efêmero: **sprites enviadas pelo painel em produção somem no próximo deploy**. Envie as sprites pelo painel local, faça commit dos arquivos novos e só então publique. (Evolução futura: Supabase Storage.)

## Primeiro deploy
1. **Supabase**: crie o projeto e copie a connection string do **Session pooler** (Project Settings → Database → Connection string). O Render free só tem IPv4, e a conexão direta do Supabase é IPv6.
2. **Render**: New → Blueprint → aponte para o repositório. Preencha:
   - `rcs-api` → `DATABASE_URL` (a string do pooler; `postgresql://` é convertida para `postgresql+asyncpg://`). `ADMIN_PASSWORD` é a senha do painel, escolhida por você. Num serviço que já existe, crie a variável em Environment.
3. **Tabelas e dados** (uma vez, da sua máquina, com a mesma `DATABASE_URL`):
   ```powershell
   cd backend
   $env:DATABASE_URL = "postgresql://..."
   python seed_data.py
   ```
   O seed cria as tabelas e carrega mapas, NPCs, monstros, itens e classes. Ele **sobrescreve** monstros/classes/itens: não rode de novo em produção sem querer perder ajustes do painel.
4. Abra `https://<rcs-api>.onrender.com/` para jogar e `/manage` para o painel: ele pede a senha (`ADMIN_PASSWORD`).

## Variáveis de ambiente
| Variável | Onde | Efeito |
|---|---|---|
| `DATABASE_URL` | rcs-api | Banco (Postgres). Vazia: usa SQLite local (`DEBUG`/`DB_URL_*`) |
| `ADMIN_PASSWORD` | rcs-api (local: `backend/.env`) | Senha do painel; protege `/api/v1/admin/*` (header `X-Admin-Password`). Vazia: o painel fica bloqueado (503) |
| `NODE_VERSION` | rcs-api | Node usado no build do jogo e do painel (fixado em `render.yaml`) |
| `PORT` | rcs-api | Dada pelo Render |

## Detalhes
- O build roda `npm ci && npm run build` em `management/` e em `frontend/` (gera os `dist/` que o FastAPI serve). O `buildFilter` do `render.yaml` só redeploya quando `backend/`, `frontend/`, `management/`, `assets/`, `requirements-api.txt` ou o próprio `render.yaml` mudam; `docs/` e `scripts/` não disparam deploy.
- Plano free: o serviço dorme após ~15 min sem uso e a primeira visita demora cerca de 1 minuto.
- Batalhas e viagens em andamento ficam em memória: use um único worker (o `startCommand` já usa um) e lembre que um deploy as encerra.
- O build do painel usa `assetsDir: "panel"` e o do jogo `assetsDir: "game"`, porque `/assets` já é das imagens.
- As migrações `ALTER TABLE` do seed só rodam em SQLite; no Postgres o `create_all` cria as tabelas já completas. Uma mudança de schema depois do deploy exige migração manual (SQL no Supabase). Exceção: as colunas `gender`, `hair` e `sitting_since` de `characters` são criadas sozinhas quando o backend sobe (`core/migrations.py`).
- Os scripts de `scripts/` limpam `DATABASE_URL` e `ADMIN_PASSWORD` do terminal ao iniciar: o jogo local sempre usa o SQLite local e a senha do `backend/.env`.
- Desenvolvimento local: `.\scripts\application.ps1` (backend + jogo em `http://localhost:5174`) ou `.\scripts\game.ps1` (também sobe o painel em 5173). Para testar o build de produção: `npm run build` em `frontend/` e `management/` e abrir `http://localhost:8001/`.
