import { useEffect, useRef, useState } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import { findPath, sameTile, stepLength, tileKey, type Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { MapGrid, MapMonster } from "../types";
import type { MapRect } from "./MapWalkLayer";
import { heading } from "./useWalker";

// The hunting ground's monsters strolling over the town map. Only decoration: the server rolls who is fought.

const MONSTERS_ON_MAP = 10; // shared among the map's monsters by their spawn chance
const SECONDS_PER_TILE = 0.55;
const REST_SECONDS = [1, 5];
const REACH = 5; // tiles a stroll may go from where it starts

interface Stroll {
  monster: MapMonster;
  tile: Tile;
  facing: string;
  path: Tile[] | null; // null = resting
  times: number[];
  started: number;
  until: number; // end of the rest (performance.now)
}

const restEnd = (now: number) => now + 1000 * (REST_SECONDS[0] + Math.random() * (REST_SECONDS[1] - REST_SECONDS[0]));
const anyOf = <T,>(list: T[]): T => list[Math.floor(Math.random() * list.length)];

/** How many of each monster: its share of MONSTERS_ON_MAP, the leftovers going to the largest remainders. */
function headcount(monsters: MapMonster[]): MapMonster[] {
  const total = monsters.reduce((sum, monster) => sum + monster.spawn_rate, 0);
  if (!total) return [];
  const shares = monsters.map((monster) => ({ monster, share: (monster.spawn_rate / total) * MONSTERS_ON_MAP }));
  let left = MONSTERS_ON_MAP - shares.reduce((sum, each) => sum + Math.floor(each.share), 0);
  const extra = new Set([...shares].sort((a, b) => (b.share % 1) - (a.share % 1)).filter(() => left-- > 0));
  return shares.flatMap((each) => Array<MapMonster>(Math.floor(each.share) + (extra.has(each) ? 1 : 0)).fill(each.monster));
}

/** Each monster on a tile of its own, away from the NPCs and the ways out. */
function spawn(grid: MapGrid, monsters: MapMonster[]): Stroll[] {
  const taken = [...Object.values(grid.npcs), ...Object.values(grid.places)];
  const tiles = grid.tiles.filter((tile) => !taken.some((other) => sameTile(other, tile)));
  return headcount(monsters).map((monster) => ({
    monster, tile: tiles.splice(Math.floor(Math.random() * tiles.length), 1)[0] ?? grid.spawn,
    facing: anyOf(["se", "sw", "ne", "nw"]), path: null, times: [], started: 0, until: restEnd(performance.now()),
  }));
}

/** Moves the stroll on to `now` and says where the monster is. */
function advance(stroll: Stroll, free: Set<string>, grid: MapGrid, now: number) {
  if (!stroll.path && now >= stroll.until && stroll.monster.details.ai !== "passive") { // a passive one never moves
    const [col, row] = stroll.tile;
    const near = grid.tiles.filter(([c, r]) => Math.max(Math.abs(c - col), Math.abs(r - row)) <= REACH);
    const path = near.length ? findPath(free, stroll.tile, anyOf(near)) : null;
    if (path && path.length > 1) {
      stroll.path = path;
      stroll.started = now;
      stroll.times = [0];
      for (let i = 1; i < path.length; i++) {
        stroll.times.push(stroll.times[i - 1] + stepLength(path[i - 1], path[i]) * SECONDS_PER_TILE);
      }
    } else stroll.until = restEnd(now);
  }
  const { path, times } = stroll;
  if (!path) return { col: stroll.tile[0], row: stroll.tile[1], walking: false };
  const elapsed = (now - stroll.started) / 1000;
  let step = 0;
  while (step < path.length - 2 && elapsed >= times[step + 1]) step++;
  const fraction = Math.min(1, (elapsed - times[step]) / (times[step + 1] - times[step]));
  const [[fromCol, fromRow], [toCol, toRow]] = [path[step], path[step + 1]];
  stroll.facing = heading(path[step], path[step + 1], stroll.facing).facing;
  if (elapsed >= times[times.length - 1]) {
    stroll.tile = path[path.length - 1];
    stroll.path = null;
    stroll.until = restEnd(now);
  }
  return { col: fromCol + (toCol - fromCol) * fraction, row: fromRow + (toRow - fromRow) * fraction, walking: true };
}

interface Shared { grid: MapGrid; rect: MapRect; scale: number }

function Stroller({ stroll, free, grid, rect, scale, size }: Shared & { stroll: Stroll; free: Set<string>; size: number }) {
  const element = useRef<HTMLDivElement>(null);
  const sheet = useSheet(stroll.monster.sheet);

  // moved and animated by hand, like the character
  useEffect(() => {
    if (!sheet) return;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const node = element.current;
      if (!node) return;
      const now = performance.now();
      const at = advance(stroll, free, grid, now);
      const clip = sheet.clips[`${at.walking ? "walk" : "idle"}_${stroll.facing}`] ?? Object.values(sheet.clips)[0];
      const index = Math.floor((now / 1000) * clip.fps) % clip.frames;
      const [x, y] = tileToPixel(at.col, at.row, grid);
      node.style.left = `${rect.left + x * scale - sheet.anchor_x * size}px`;
      node.style.top = `${rect.top + y * scale - sheet.anchor_y * size}px`;
      node.style.width = `${sheet.frame_w * size}px`;
      node.style.height = `${sheet.frame_h * size}px`;
      node.style.backgroundSize = `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`;
      node.style.backgroundPosition = `${-index * sheet.frame_w * size}px ${-clip.row * sheet.frame_h * size}px`;
      node.style.imageRendering = size < 1 ? "auto" : "pixelated";
      node.style.zIndex = String(Math.round(y));
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, stroll, free, grid, rect, scale, size]);

  if (!sheet) return null;
  return <div ref={element} className="map-hero map-monster" role="img" aria-label={stroll.monster.name}
              style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }} />;
}

export function MapMonsters({ monsters, spriteScale, grid, rect, scale }: Shared & { monsters: MapMonster[]; spriteScale: number }) {
  const [strolls] = useState(() => spawn(grid, monsters));
  const [free] = useState(() => new Set(grid.tiles.map(tileKey)));
  return <>{strolls.map((stroll, index) => (
    <Stroller key={index} stroll={stroll} free={free} grid={grid} rect={rect} scale={scale} size={spriteScale * scale} />
  ))}</>;
}
