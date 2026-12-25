import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { findPath, sameTile, tileKey, type Tile } from "../lib/tileWalk";
import { facingFor } from "../pages/battle/model";
import type { GameMap } from "../types";

export const SECONDS_PER_TILE = 0.16; // map tiles are half the battle's, so half the time per step or less

interface Walk { path: Tile[]; started: number }

export interface Pose { col: number; row: number; facing: string; walking: boolean }

export interface Walker {
  walking: boolean;
  free: Set<string>;
  /** where the character is right now (mid-step included) */
  pose: () => Pose;
  /** walks to the tile; resolves true on arriving, false if stopped, replaced or unreachable */
  walkTo: (tile: Tile) => Promise<boolean>;
  stop: () => void;
}

const storageKey = (characterId: number) => `rcs_map_pos_${characterId}`;

/** Where the character shows up: where it was on this map, else by the way back to the map it came from. The place
 *  inside a map is only how the screen looks, so it is kept in this browser; the server knows just the map. */
function startTile(map: GameMap, characterId: number): Tile {
  const grid = map.grid!;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(characterId)) ?? "null") as { mapId: string; tile: Tile } | null;
    if (saved?.mapId === map.id) {
      if (grid.tiles.some((tile) => sameTile(tile, saved.tile))) return saved.tile;
    } else if (saved) {
      const back = map.places.find((place) => place.target?.map_id === saved.mapId);
      if (back && grid.places[back.id]) return grid.places[back.id];
    }
  } catch { /* a damaged value: start at the spawn point */ }
  return grid.spawn;
}

/** The character walking over the map's tiles. A map without a grid (a building's inside) never walks. */
export function useWalker(map: GameMap, characterId: number): Walker {
  const free = useMemo(() => new Set((map.grid?.tiles ?? []).map(tileKey)), [map]);
  const [at] = useState(() => ({ tile: (map.grid ? startTile(map, characterId) : [0, 0]) as Tile, facing: "" }));
  const walk = useRef<Walk | null>(null);
  const timer = useRef<number>();
  const settle = useRef<(arrived: boolean) => void>();
  const [walking, setWalking] = useState(false);

  const pose = useCallback((): Pose => {
    const current = walk.current;
    if (current) {
      const progress = (performance.now() - current.started) / 1000 / SECONDS_PER_TILE;
      const step = Math.min(Math.floor(progress), current.path.length - 2);
      const [fromCol, fromRow] = current.path[step];
      const [toCol, toRow] = current.path[step + 1];
      const fraction = Math.min(1, progress - step);
      return { col: fromCol + (toCol - fromCol) * fraction, row: fromRow + (toRow - fromRow) * fraction,
               facing: facingFor(toCol - fromCol, toRow - fromRow), walking: true };
    }
    return { col: at.tile[0], row: at.tile[1], facing: at.facing, walking: false };
  }, [at]);

  const save = useCallback(() => {
    if (map.grid) localStorage.setItem(storageKey(characterId), JSON.stringify({ mapId: map.id, tile: at.tile }));
  }, [at, map, characterId]);

  /** Ends the walk on the tile nearest to where the character is. */
  const halt = useCallback((arrived: boolean) => {
    window.clearTimeout(timer.current);
    if (walk.current) {
      const now = pose();
      at.tile = [Math.round(now.col), Math.round(now.row)];
      at.facing = now.facing;
      walk.current = null;
    }
    save();
    const done = settle.current;
    settle.current = undefined;
    done?.(arrived);
  }, [at, pose, save]);

  const stop = useCallback(() => { halt(false); setWalking(false); }, [halt]);

  const walkTo = useCallback((tile: Tile) => {
    halt(false); // a new order replaces the one being walked
    const path = findPath(free, at.tile, tile);
    if (!path || path.length < 2) {
      setWalking(false);
      return Promise.resolve(!!path);
    }
    walk.current = { path, started: performance.now() };
    setWalking(true);
    return new Promise<boolean>((resolve) => {
      settle.current = resolve;
      timer.current = window.setTimeout(() => {
        halt(true);
        setWalking(false);
      }, (path.length - 1) * SECONDS_PER_TILE * 1000);
    });
  }, [at, free, halt]);

  // leaving the screen (or arriving on it) keeps the place
  useEffect(() => { save(); return () => halt(false); }, [halt, save]);

  return { walking, free, pose, walkTo, stop };
}
