# Documentação do Ragnarok Chaos Saga

Ragnarok Chaos Saga é um RPG web (responsivo, roda no celular) com tema de Ragnarok Online. Um backend Python guarda **toda a regra de negócio** e um frontend React só exibe o jogo e envia as ações do jogador:

- **`backend/`**: API em FastAPI com SQLAlchemy assíncrono e SQLite. Guarda personagens, mapas, monstros, jobs e skills.
- **`frontend/`**: React 18 + TypeScript + Vite. Só renderiza (telas, canvas da batalha, animação de sprites) e chama a API; não calcula dano, EXP, drops, viagem nem preços.

## Por onde começar

| Documento                                                     | O que explica                                                                                                                                      |
| ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Histórico de versões](versoes.md)                            | O que mudou em cada versão, como numerar e lançar uma nova                                                                                         |
| [Arquitetura geral](arquitetura.md)                           | Pastas, responsabilidades de cada parte, como rodar o projeto, assets                                                                              |
| [Integração frontend/backend](integracao-frontend-backend.md) | Como o app chama a API, `ApiClient`, services, estado de sessão, fluxo de telas                                                                    |
| [Endpoints do backend](endpoints-backend.md)                  | Cada rota da API, parâmetros, respostas e erros                                                                                                    |
| [Modelo de dados](modelo-de-dados.md)                         | Tabelas, relacionamentos, `seed_data.py`, como mudar o schema                                                                                      |
| [Criação e seleção de personagens](personagens.md)            | Criar, listar e escolher personagens; perfil; o que ainda falta                                                                                    |
| [Histórico de batalhas](historico-de-batalhas.md)             | A tela "Battle History" do menu: as últimas 10 caçadas com números e log                                                                           |
| [Músicas](musicas.md)                                         | Qual música toca em cada tela e as configurações de som                                                                                            |
| [Atributos](atributos.md)                                     | Os seis atributos, pontos por nível, fórmulas, acerto, crítico, dano e AP/ASPD                                                                     |
| [Inventário](inventario.md)                                   | Tela Inventory: bolsa 8×5, slots de equipamento, arrastar itens, detalhes do item; itens (tipo, taxa de drop) e drops de monstros                  |
| [Skills](skills.md)                                           | skills por classe, o que cada uma faz e como usar                                                                                                  |
| [Party](party.md)                                             | grupo com os outros personagens e caçadas em grupo                                                                                                 |
| [Painel de gerenciamento](gerenciamento.md)                   | App React em `management/` para editar personagens, monstros, classes, itens, drops e sprite sheets; `scripts/management.ps1`; API `/api/v1/admin` |
| [Deploy](deploy.md)                                           | Render (um único serviço `rcs-api`: jogo em `/`, painel em `/manage`) e Supabase: assets, variáveis de ambiente, primeiro deploy                   |
| [Mapas e navegação](mapas-e-navegacao.md)                     | Rotas de mapa, tela de mapa, botão Hunt, navegação entre mapas                                                                                     |
| [Sistema de combate](sistema-de-combate.md)                   | Como a batalha funciona hoje: estado, turnos, ações, IA, tabuleiro                                                                                 |
| [Progressão de level](progressao-de-level.md)                 | EXP necessária por nível (1 a 99), barra de EXP e como o nível sobe                                                                                |
| [Regra de experiência](regra-de-experiencia.md)               | EXP por monstro abatido, conforme a diferença de nível; tabela e exemplos                                                                          |
| [Sprites e animação](sprites-e-animacao.md)                   | Pipeline `.spr`/`.act` → sprite sheet, formato do JSON, como os frames são desenhados                                                              |

## Resumo em uma frase por camada

- **Dados**: definidos em `backend/seed_data.py` e gravados em `backend/ragnarokcs.db`. Não há painel de administração nem migrações.
- **API**: `/api/v1/characters` (inventário e viagem), `/api/v1/maps`, `/api/v1/battles`, `/api/v1/ports`, `/api/v1/sprites` e `/api/v1/game/config` na porta **8001**.
- **App**: telas em `frontend/src/pages/`, peças visuais em `frontend/src/components/`, chamadas HTTP em `frontend/src/api/`, estado da sessão em `frontend/src/state/`.
- **Batalha**: o combate roda **no servidor** (`backend/core/battle_engine.py`). O cliente envia mover/atacar/encerrar turno, recebe `{events, state}`, anima os eventos num canvas e adota o estado do servidor. EXP, level, drops e penalidade de morte são resolvidos no `finish`.
