import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { findPath, sameTile, stepLength, tileKey, type Tile } from "../lib/tileWalk";
import type { GameMap } from "../types";

export const SECONDS_PER_TILE = 0.3; // one straight step over a map tile; a diagonal takes as long as it looks

/** `times[i]`: seconds after the start at which the character reaches path[i] */
interface Walk { path: Tile[]; times: number[]; started: number }

/** The sprite's direction for a step, by where it goes on screen. `straight` is set when that is exactly up, down,
 *  left or right; `facing` is then the closest diagonal, for sheets without straight walks. */
export function heading([fromCol, fromRow]: Tile, [toCol, toRow]: Tile, before: string): { facing: string; straight?: string } {
  const [dc, dr] = [toCol - fromCol, toRow - fromRow];
  const [across, down] = [dc - dr, dc + dr];
  const side = across > 0 ? "e" : across < 0 ? "w" : before.endsWith("w") ? "w" : "e";
  return { facing: (down < 0 ? "n" : "s") + side,
           straight: across === 0 ? (down < 0 ? "n" : "s") : down === 0 ? side : undefined };
}

export interface Pose { col: number; row: number; facing: string; straight?: string; walking: boolean }

export interface Walker {
  walking: boolean;
  free: Set<string>;
  /** where the character is right now (mid-step included) */
  pose: () => Pose;
  /** walks to the tile; resolves true on arriving, false if stopped, replaced or unreachable */
  walkTo: (tile: Tile) => Promise<boolean>;
  stop: () => void;
  /** puts the character on a tile at once, walkable or not (a bed); `keepFacing` after a portal */
  place: (tile: Tile, keepFacing?: boolean) => void;
  /** which of the ways to the next map was taken, so the arrival there matches */
  leaveBy: (door: number) => void;
  /** off the walkable tiles (on a bed): the free tile to step down to; null otherwise */
  wayOff: () => Tile | null;
}

const storageKey = (characterId: number) => `rcs_map_pos_${characterId}`;

/** The way the character was facing when it last stopped, kept with its place. */
function lastHeading(characterId: number): { facing: string; straight?: string } {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(characterId)) ?? "null");
    return { facing: saved?.facing ?? "", straight: saved?.straight };
  } catch {
    return { facing: "" };
  }
}

/** Where the character shows up: where it was on this map, else by the way back to the map it came from. The place
 *  inside a map is only how the screen looks, so it is kept in this browser; the server knows just the map. */
function startTile(map: GameMap, characterId: number): Tile {
  const grid = map.grid!;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(characterId)) ?? "null") as
      { mapId: string; tile: Tile; door?: number } | null;
    if (saved?.mapId === map.id) {
      if ([...grid.tiles, ...grid.beds].some((tile) => sameTile(tile, saved.tile))) return saved.tile;
    } else if (saved) {
      // two maps may be linked by more than one way (the academy's stairs): arrive by the one that matches
      const ways = map.places.filter((place) => place.target?.map_id === saved.mapId);
      const back = ways[saved.door ?? 0] ?? ways[0];
      if (back && grid.places[back.id]) return grid.places[back.id];
    }
  } catch { /* a damaged value: start at the spawn point */ }
  return grid.spawn;
}

/** The character walking over the map's tiles. A map without a grid (a building's inside) never walks. */
export function useWalker(map: GameMap, characterId: number): Walker {
  const free = useMemo(() => new Set((map.grid?.tiles ?? []).map(tileKey)), [map]);
  const [at] = useState(() => ({ tile: (map.grid ? startTile(map, characterId) : [0, 0]) as Tile, ...lastHeading(characterId), door: 0 }));
  const walk = useRef<Walk | null>(null);
  const timer = useRef<number>();
  const settle = useRef<(arrived: boolean) => void>();
  const [walking, setWalking] = useState(false);

  const pose = useCallback((): Pose => {
    const current = walk.current;
    if (current) {
      const elapsed = (performance.now() - current.started) / 1000;
      let step = 0;
      while (step < current.path.length - 2 && elapsed >= current.times[step + 1]) step++;
      const [fromCol, fromRow] = current.path[step];
      const [toCol, toRow] = current.path[step + 1];
      const fraction = Math.min(1, (elapsed - current.times[step]) / (current.times[step + 1] - current.times[step]));
      return { col: fromCol + (toCol - fromCol) * fraction, row: fromRow + (toRow - fromRow) * fraction,
               ...heading(current.path[step], current.path[step + 1], at.facing), walking: true };
    }
    return { col: at.tile[0], row: at.tile[1], facing: at.facing, straight: at.straight, walking: false };
  }, [at]);

  const save = useCallback(() => {
    if (map.grid) localStorage.setItem(storageKey(characterId),
        JSON.stringify({ mapId: map.id, tile: at.tile, facing: at.facing, straight: at.straight, door: at.door }));
  }, [at, map, characterId]);

  /** Ends the walk on the tile nearest to where the character is. */
  const halt = useCallback((arrived: boolean) => {
    window.clearTimeout(timer.current);
    if (walk.current) {
      const now = pose();
      at.tile = [Math.round(now.col), Math.round(now.row)];
      at.facing = now.facing;
      at.straight = now.straight;
      walk.current = null;
    }
    save();
    const done = settle.current;
    settle.current = undefined;
    done?.(arrived);
  }, [at, pose, save]);

  const stop = useCallback(() => { halt(false); setWalking(false); }, [halt]);

  const wayOff = useCallback((): Tile | null => {
    if (!map.grid || walk.current || free.has(tileKey(at.tile))) return null;
    // nearest on screen: a tile is twice as wide as it is tall
    const far = ([col, row]: Tile) => {
      const [dc, dr] = [col - at.tile[0], row - at.tile[1]];
      return ((dc - dr) * 2) ** 2 + (dc + dr) ** 2;
    };
    return map.grid.tiles.reduce((best, tile) => (far(tile) < far(best) ? tile : best));
  }, [at, free, map]);

  const place = useCallback((tile: Tile, keepFacing = false) => {
    halt(false);
    setWalking(false);
    at.tile = tile;
    if (!keepFacing) {
      at.facing = "";
      at.straight = undefined;
    }
    save();
  }, [at, halt, save]);

  const leaveBy = useCallback((door: number) => { at.door = door; save(); }, [at, save]);

  const walkTo = useCallback((tile: Tile) => {
    halt(false); // a new order replaces the one being walked
    const down = wayOff();
    const rest = findPath(free, down ?? at.tile, tile);
    const path = down && rest ? [at.tile, ...rest] : rest;
    if (!path || path.length < 2) {
      setWalking(false);
      return Promise.resolve(!!path);
    }
    const times = [0];
    for (let i = 1; i < path.length; i++) times.push(times[i - 1] + stepLength(path[i - 1], path[i]) * SECONDS_PER_TILE);
    walk.current = { path, times, started: performance.now() };
    setWalking(true);
    return new Promise<boolean>((resolve) => {
      settle.current = resolve;
      timer.current = window.setTimeout(() => {
        halt(true);
        setWalking(false);
      }, times[times.length - 1] * 1000);
    });
  }, [at, free, halt, wayOff]);

  // leaving the screen (or arriving on it) keeps the place
  useEffect(() => { save(); return () => halt(false); }, [halt, save]);

  return { walking, free, pose, walkTo, stop, place, leaveBy, wayOff };
}
