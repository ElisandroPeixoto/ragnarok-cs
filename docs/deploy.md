# Deploy (Render + Supabase)

O jogo roda em dois serviços web do Render, descritos em `render.yaml` (Blueprint), com o banco no Supabase:

| Serviço | O que é | Comando |
|---|---|---|
| `rcs-api` | Backend FastAPI + painel de gerenciamento (build de `management/`) + `/assets` | `uvicorn main:app` em `backend/` |
| `rcs-game` | O jogo em Flet web | `python main.py` em `frontend/` (usa `PORT`) |

O painel de gerenciamento abre na raiz do `rcs-api` (`https://<rcs-api>.onrender.com/`), a documentação da API em `/docs`.

## Assets
- Ficam **no repositório** (`assets/`). O `rcs-api` os serve em `/assets` (usado pelo painel) e o `rcs-game` os serve ao navegador (Flet `assets_dir`). Mudar uma imagem = commit + deploy.
- O disco do Render é efêmero: **sprites enviadas pelo painel em produção somem no próximo deploy**. Envie as sprites pelo painel local, faça commit dos arquivos novos e só então publique. (Evolução futura: Supabase Storage.)

## Primeiro deploy
1. **Supabase**: crie o projeto e copie a connection string do **Session pooler** (Project Settings → Database → Connection string). O Render free só tem IPv4, e a conexão direta do Supabase é IPv6.
2. **Render**: New → Blueprint → aponte para o repositório. Preencha:
   - `rcs-api` → `DATABASE_URL` (a string do pooler; `postgresql://` é convertida para `postgresql+asyncpg://`). `ADMIN_TOKEN` é gerado pelo Render (Environment do serviço).
   - `rcs-game` → `RCS_API_URL` = `https://<rcs-api>.onrender.com` (sem barra no final).
3. **Tabelas e dados** (uma vez, da sua máquina, com a mesma `DATABASE_URL`):
   ```powershell
   cd backend
   $env:DATABASE_URL = "postgresql://..."
   python seed_data.py
   ```
   O seed cria as tabelas e carrega mapas, NPCs, monstros, itens e classes. Ele **sobrescreve** monstros/classes/itens: não rode de novo em produção sem querer perder ajustes do painel.
4. Abra o painel: o navegador pede o `ADMIN_TOKEN` na primeira vez e o guarda (localStorage).

## Variáveis de ambiente
| Variável | Onde | Efeito |
|---|---|---|
| `DATABASE_URL` | rcs-api | Banco (Postgres). Vazia: usa SQLite local (`DEBUG`/`DB_URL_*`) |
| `ADMIN_TOKEN` | rcs-api | Protege `/api/v1/admin/*` (header `X-Admin-Token`). Vazia: sem proteção (só local) |
| `RCS_API_URL` | rcs-game | Endereço do backend. Padrão `http://localhost:8001` |
| `PORT` | rcs-game | Dada pelo Render; com ela o `frontend/main.py` sobe em modo web |

## Detalhes
- Plano free: o serviço dorme após ~15 min sem uso e a primeira visita demora cerca de 1 minuto. O `rcs-game` espera o `rcs-api` acordar (até ~2 min) antes de registrar as rotas dos mapas.
- O Flet web mantém todos os jogadores em um processo; o estado da sessão (`services/session_state.py`) é por página, então cada aba tem o seu personagem.
- Rodar o web localmente: `$env:PORT=8555; python main.py` em `frontend/` e abra `http://localhost:8555`.
- O build do painel usa `assetsDir: "panel"` porque `/assets` já é das imagens do jogo.
- As migrações `ALTER TABLE` do seed só rodam em SQLite; no Postgres o `create_all` cria as tabelas já completas. Uma mudança de schema depois do deploy exige migração manual (SQL no Supabase).
- Os scripts de `scripts/` (`game.ps1`, `management.ps1`, `application.ps1`) limpam `DATABASE_URL`, `ADMIN_TOKEN` e `RCS_API_URL` ao iniciar: o jogo local sempre usa o SQLite local, mesmo que a janela ainda tenha as variáveis do deploy (por exemplo, depois de rodar o seed em produção).
