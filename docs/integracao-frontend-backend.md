# Integração frontend/backend

O frontend (React + TypeScript) conversa com o backend apenas por HTTP/JSON. Toda regra de negócio fica no backend; o frontend exibe imagens e dados e envia as ações do jogador.

## Camadas no frontend

```
pages/*.tsx ──► api/endpoints.ts ──► api/client.ts ──► /api/v1 (proxy do Vite em dev, mesma origem em produção)
(tela)          (funções por domínio)  (fetch, ApiError, 2 retentativas em erro de rede)
```

- `src/api/client.ts`: `request()` com `fetch`; erros HTTP viram `ApiError(status, detail)`; falhas de rede são repetidas 2 vezes.
- `src/api/endpoints.ts`: funções por domínio (characters, maps, inventory, battles, game, ports, sprites).
- `src/state/session.tsx`: `SessionProvider` guarda o personagem escolhido (id em `localStorage`, chave `rcs_character_id`) e o recarrega do backend ao abrir o app. O personagem **nunca é uma cópia local**: depois de cada ação a resposta do backend substitui o estado.
- Em dev o Vite (porta 5174) faz proxy de `/api` e `/assets` para o backend (8001). Em produção o próprio FastAPI serve o jogo (`frontend/dist`), então tudo é mesma origem.

## Rotas do frontend (`src/App.tsx`)

| Rota | Tela |
|---|---|
| `/` | Start |
| `/characters` | seleção de personagem |
| `/characters/new` | criação |
| `/profile` | perfil |
| `/inventory` | inventário (arrastar com mouse ou toque) |
| `/map/:mapId` | mapa (zoom/pan, NPCs, viagem, Hunt, porto, loja) |
| `/battle/:battleId` | batalha (canvas) |

As páginas são carregadas sob demanda (`React.lazy`). Abaixo de 760 px a barra lateral vira uma barra de abas inferior e a batalha ocupa a tela toda.

## O que o servidor decide

| Assunto | Endpoint | Regra no servidor |
|---|---|---|
| Batalha | `POST /battles/`, `/{id}/move`, `/attack`, `/end-turn`, `/timeout`, `/finish`, `DELETE /{id}` | tabuleiro, caminhos, dano, IA, turnos, relógio de turno, fim |
| Resultado | `POST /battles/{id}/finish` | EXP, level, penalidade de morte, drops (a partir das mortes registradas no servidor) |
| Viagem | `POST /characters/{id}/travel`, `/travel/arrive`, `DELETE /travel` | rota existente, duração (`travel_seconds`, padrão 5 s), local só muda ao chegar |
| Porto | `GET /ports`, `POST /ports/sail` | destinos e tarifas |
| Sprites | `GET /sprites/{name}` | JSON do sprite sheet (cacheado; upload no painel limpa o cache) |
| Layout da bolsa | `GET /game/config` | colunas, linhas e abas do inventário |

O personagem devolvido já traz `sheet` e `avatar` (vindos do job), então o cliente não precisa conhecer essa relação.

## Fluxo da batalha

```mermaid
sequenceDiagram
    actor U as Jogador
    participant F as Frontend
    participant B as Backend
    U->>F: Hunt
    F->>B: POST /battles/ {character_id, map_id}
    B-->>F: {events: [], state}
    U->>F: toca num tile / ataca
    F->>B: POST /battles/{id}/move | /attack
    B-->>F: {events, state}
    Note over F: anima os eventos (andar, golpe, log) e depois adota state
    U->>F: Turn End (ou o relógio chega a 0)
    F->>B: POST /end-turn | /timeout
    B-->>F: {events dos monstros + novo turno, state}
    alt fim da batalha
        F->>B: POST /battles/{id}/finish
        B-->>F: {report, character, drops}
        F->>F: volta para /map/{id} e abre o resultado
    else Leave
        F->>B: DELETE /battles/{id}
    end
```

Cada evento é `move`, `attack`, `turn` ou `end` e carrega as linhas de log correspondentes, de modo que o log aparece de forma progressiva durante a animação. O prazo do turno no servidor é `agora + 30 s + duração da animação`; o relógio do cliente só começa depois da animação. `finish` só funciona uma vez por batalha.

## Pontos de atenção

- **Sem autenticação** no jogo: qualquer cliente pode listar e criar personagens. O painel `/api/v1/admin` exige a senha `ADMIN_PASSWORD`.
- **Batalhas em memória**: ficam no processo (TTL 2 h, máximo 500). Reiniciar o servidor encerra as batalhas em andamento; rode com um único worker.
- **Erros**: `ApiError` é mostrado na tela (diálogo ou mensagem), não só no console.
