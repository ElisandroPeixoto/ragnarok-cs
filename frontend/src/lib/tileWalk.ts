// Paths over the map's walkable tiles (backend/core/map_grid.py). Same moves as the battle board: four neighbours.
export type Tile = [number, number];

export const tileKey = ([col, row]: Tile) => `${col},${row}`;
export const sameTile = (a: Tile, b: Tile) => a[0] === b[0] && a[1] === b[1];

const NEIGHBOURS: Tile[] = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/** Shortest path (BFS) from one tile to another, both included; null when there is none. */
export function findPath(free: Set<string>, from: Tile, to: Tile): Tile[] | null {
  if (!free.has(tileKey(to))) return null;
  const cameFrom = new Map<string, Tile | null>([[tileKey(from), null]]);
  const queue: Tile[] = [from];
  for (let head = 0; head < queue.length && !cameFrom.has(tileKey(to)); head++) {
    for (const [dc, dr] of NEIGHBOURS) {
      const next: Tile = [queue[head][0] + dc, queue[head][1] + dr];
      if (!free.has(tileKey(next)) || cameFrom.has(tileKey(next))) continue;
      cameFrom.set(tileKey(next), queue[head]);
      queue.push(next);
    }
  }
  if (!cameFrom.has(tileKey(to))) return null;
  const path: Tile[] = [];
  for (let tile: Tile | null = to; tile; tile = cameFrom.get(tileKey(tile)) ?? null) path.push(tile);
  return path.reverse();
}

/** The free tiles touching `tile` (where one stands to talk to the NPC on it). */
export const besideTile = (free: Set<string>, tile: Tile): Tile[] =>
  NEIGHBOURS.map(([dc, dr]): Tile => [tile[0] + dc, tile[1] + dr]).filter((next) => free.has(tileKey(next)));
