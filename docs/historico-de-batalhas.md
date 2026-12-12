# Histórico de batalhas

A opção **Battle History** do menu lateral (`/battles`, `frontend/src/pages/BattleHistory.tsx`) mostra as **últimas 10 caçadas** do personagem, com estatísticas e o log de cada uma.

## O que é guardado

Quando uma caçada acaba, o servidor grava uma linha em `battle_records` ([Modelo de dados](modelo-de-dados.md)):

- **Vitória / Derrota**: gravada em `POST /battles/{id}/finish`, junto com o resultado (EXP ganha ou perdida, nível alcançado, itens).
- **Left**: gravada em `DELETE /battles/{id}` (o botão Leave). Não paga nada, mas o dano recebido e o log ficam no histórico.
- Fechar a página sem fazer nada não grava nada: a batalha só existe na memória do servidor até alguém encerrá-la.

Só as **10 mais recentes de cada personagem** são mantidas (`RECORDS_KEPT` em `backend/core/battle_history.py`): ao gravar a 11ª, a mais antiga é apagada. Apagar o personagem apaga o histórico dele.

## A tela

À esquerda, a lista das 10 batalhas (resultado em cor, mapa, data e hora, nº de monstros e a EXP da vitória). À direita, os detalhes da batalha escolhida (a mais recente vem selecionada):

| Bloco | Conteúdo |
|---|---|
| Números | duração, rodadas, monstros derrotados, dano causado e recebido, HP no começo → fim, EXP ganha/perdida, nível alcançado |
| Ataques | acertos, erros e críticos do herói e dos monstros |
| Monstros | cada monstro da caçada com o dano que levou (e "alive" se sobreviveu) |
| Items | os drops recebidos |
| Battle log | as mesmas linhas do log da tela de batalha (`LogRow`) |

## Endpoint

`GET /api/v1/characters/{id}/battles`: veja [Endpoints do backend](endpoints-backend.md).

## Detalhes

- Os acertos/erros saem do próprio log (`attack_stats`), que já registra `miss` e `critical` de cada ataque.
- O HP do começo é o HP do herói ao fim mais o dano recebido (nada cura durante a caçada).
- A tabela é criada sozinha quando o backend sobe (`create_all` no `lifespan`), então bancos antigos e o deploy no Render não precisam de migração manual.
