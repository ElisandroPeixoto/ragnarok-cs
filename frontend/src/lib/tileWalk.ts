// Paths over the map's walkable tiles (backend/core/map_grid.py): eight directions, unlike the battle board's four.
export type Tile = [number, number];

export const tileKey = ([col, row]: Tile) => `${col},${row}`;
export const sameTile = (a: Tile, b: Tile) => a[0] === b[0] && a[1] === b[1];

const NEIGHBOURS: Tile[] = [[1, 0], [-1, 0], [0, 1], [0, -1]];

const DIAGONALS: Tile[] = [[1, 1], [1, -1], [-1, 1], [-1, -1]];

/** How long a step is on screen, in straight steps: tiles are twice as wide as tall, so the two diagonals differ. */
export function stepLength([fromCol, fromRow]: Tile, [toCol, toRow]: Tile): number {
  const [dc, dr] = [toCol - fromCol, toRow - fromRow];
  return Math.hypot((dc - dr) * 2, dc + dr) / Math.hypot(2, 1);
}

/** Shortest way on screen from one tile to another, both included; null when there is none. */
export function findPath(free: Set<string>, from: Tile, to: Tile): Tile[] | null {
  if (!free.has(tileKey(to))) return null;
  const open = (col: number, row: number) => free.has(tileKey([col, row]));
  const cost = new Map<string, number>([[tileKey(from), 0]]);
  const cameFrom = new Map<string, Tile>();
  const done = new Set<string>();
  const queue: Tile[] = [from];
  while (queue.length) { // Dijkstra: a map has a few hundred tiles, so looking for the nearest one by hand is enough
    let best = 0;
    for (let i = 1; i < queue.length; i++) {
      if (cost.get(tileKey(queue[i]))! < cost.get(tileKey(queue[best]))!) best = i;
    }
    const [tile] = queue.splice(best, 1);
    const key = tileKey(tile);
    if (sameTile(tile, to)) break;
    if (done.has(key)) continue;
    done.add(key);
    for (const [dc, dr] of [...NEIGHBOURS, ...DIAGONALS]) {
      const next: Tile = [tile[0] + dc, tile[1] + dr];
      // a diagonal does not squeeze past a blocked corner
      if (!open(...next) || (dc && dr && !(open(tile[0] + dc, tile[1]) && open(tile[0], tile[1] + dr)))) continue;
      const total = cost.get(key)! + stepLength(tile, next);
      if (total >= (cost.get(tileKey(next)) ?? Infinity)) continue;
      cost.set(tileKey(next), total);
      cameFrom.set(tileKey(next), tile);
      queue.push(next);
    }
  }
  if (!cost.has(tileKey(to))) return null;
  const path: Tile[] = [to];
  while (!sameTile(path[0], from)) path.unshift(cameFrom.get(tileKey(path[0]))!);
  return path;
}

/** The free tiles touching `tile` (where one stands to talk to the NPC on it). */
export const besideTile = (free: Set<string>, tile: Tile): Tile[] =>
  NEIGHBOURS.map(([dc, dr]): Tile => [tile[0] + dc, tile[1] + dr]).filter((next) => free.has(tileKey(next)));
