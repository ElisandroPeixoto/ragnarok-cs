# Party

Na opção **Party** da sidebar, o personagem em uso forma um grupo com os outros personagens da conta: até **5**, contando ele. O grupo é de cada personagem (`characters.party`, ids dos companheiros).

## No mapa

Os companheiros andam em fila atrás do personagem em uso (o líder), pelo mesmo caminho, cada um com o nome sobre a cabeça, e sentam quando o líder senta (só a imagem: o HP deles não se recupera por isso). É só na tela (`frontend/src/components/MapParty.tsx`): o mapa salvo de cada companheiro não muda, e eles não precisam estar no mesmo mapa.

## Na caçada

- Todos os que podem lutar entram no Hunt. Quem está **sem arma equipada ou sem HP fica de fora** (a tela Party avisa). Quem estava sentado levanta.
- **Você joga cada um no turno dele**: primeiro o personagem em uso, depois os companheiros, depois os monstros. Cada um tem o próprio AP, skills (nos níveis dele), efeitos e relógio de 30 s. Na batalha, o que está jogando tem a base com borda branca, e o painel Skills mostra o nome.
- Cada companheiro soma **1 monstro** a cada [grupo do mapa](sistema-de-combate.md#grupos-de-monstros-no-mapa) (já visível antes da caçada).
- A caçada termina em derrota quando **todos** os personagens caem.
- O HP de cada um é salvo como o do personagem em uso.

## Recompensa

- **Vitória:** a EXP é dividida entre os que ficaram de pé (cada um calcula a sua pelo próprio level, `exp_gain // sobreviventes`). Quem caiu não ganha nem perde. Os **itens vão para o personagem em uso**, mesmo que ele tenha caído.
- **Derrota:** todos perdem 20% da EXP dentro do level atual.
- O [histórico de batalhas](historico-de-batalhas.md) fica no personagem em uso; os danos registrados são os do grupo todo.

## API

`PUT /api/v1/characters/{id}/party` com `{"members": [ids]}` (até 4). **422** se passar do limite, repetir o próprio personagem ou citar um que não existe. Salvar abandona a caçada em aberto. Apagar um personagem o tira de todos os grupos. A coluna `party` é criada ao subir o backend.
