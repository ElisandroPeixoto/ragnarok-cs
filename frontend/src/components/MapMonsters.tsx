import { useEffect, useMemo, useRef } from "react";
import { Swords } from "lucide-react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import { findPath, sameTile, stepLength, tileKey, type Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { MapGrid, MapMonster, MonsterSpot } from "../types";
import type { MapRect } from "./MapWalkLayer";
import { heading } from "./useWalker";

// The groups of monsters over the town map. The server says who is in each and where the group stands; how they stroll
// around there is only how the screen looks. Clicking any of a group picks it, and its Hunt button shows over it.

const SECONDS_PER_TILE = 0.55;
const REST_SECONDS = [1, 5];
const REACH = 3; // tiles a monster may be from its group's place

interface Stroll {
  monster: MapMonster;
  home: Tile;
  tile: Tile;
  facing: string;
  path: Tile[] | null; // null = resting
  times: number[];
  started: number;
  until: number; // end of the rest (performance.now)
  /** where it was last drawn, in the map frame: its middle and the top of its figure */
  at?: [number, number];
}

const restEnd = (now: number) => now + 1000 * (REST_SECONDS[0] + Math.random() * (REST_SECONDS[1] - REST_SECONDS[0]));
const anyOf = <T,>(list: T[]): T => list[Math.floor(Math.random() * list.length)];
const around = (grid: MapGrid, [col, row]: Tile) =>
  grid.tiles.filter(([c, r]) => Math.max(Math.abs(c - col), Math.abs(r - row)) <= REACH);

/** Each monster of the group on a tile of its own near the group's place. */
function gather(grid: MapGrid, spot: MonsterSpot, monsters: MapMonster[]): Stroll[] {
  const taken = [...Object.values(grid.npcs), ...Object.values(grid.places)];
  const tiles = around(grid, spot.tile).filter((tile) => !taken.some((other) => sameTile(other, tile)));
  return spot.monsters.flatMap((name) => {
    const monster = monsters.find((each) => each.name === name);
    if (!monster) return [];
    const tile = tiles.splice(Math.floor(Math.random() * tiles.length), 1)[0] ?? spot.tile;
    return [{ monster, home: spot.tile, tile, facing: anyOf(["se", "sw", "ne", "nw"]), path: null, times: [],
              started: 0, until: restEnd(performance.now()) }];
  });
}

/** Moves the stroll on to `now` and says where the monster is. */
function advance(stroll: Stroll, free: Set<string>, grid: MapGrid, now: number) {
  if (!stroll.path && now >= stroll.until && stroll.monster.details.ai !== "passive") { // a passive one never moves
    const near = around(grid, stroll.home);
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

function Stroller({ stroll, free, grid, rect, scale, size, selected, label, focusable, onPick }: Shared & {
  stroll: Stroll; free: Set<string>; size: number; selected: boolean; label: string; focusable: boolean; onPick: () => void;
}) {
  const element = useRef<HTMLDivElement>(null);
  const target = useRef<HTMLButtonElement>(null);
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
      const top = rect.top + y * scale - sheet.anchor_y * size;
      node.style.left = `${rect.left + x * scale - sheet.anchor_x * size}px`;
      node.style.top = `${top}px`;
      node.style.width = `${sheet.frame_w * size}px`;
      node.style.height = `${sheet.frame_h * size}px`;
      node.style.backgroundSize = `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`;
      node.style.backgroundPosition = `${-index * sheet.frame_w * size}px ${-clip.row * sheet.frame_h * size}px`;
      node.style.imageRendering = size < 1 ? "auto" : "pixelated";
      node.style.zIndex = String(Math.round(y));
      // only the drawn figure takes the click, not the whole frame
      const [bx, by, bw, bh] = clip.box ?? [0, 0, sheet.frame_w, sheet.frame_h];
      stroll.at = [rect.left + x * scale, top + by * size];
      const hit = target.current;
      if (!hit) return;
      hit.style.left = `${bx * size}px`;
      hit.style.top = `${by * size}px`;
      hit.style.width = `${bw * size}px`;
      hit.style.height = `${bh * size}px`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, stroll, free, grid, rect, scale, size]);

  if (!sheet) return null;
  return (
    <div ref={element} className={`map-hero map-monster ${selected ? "selected" : ""}`}
         style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }}>
      <button ref={target} type="button" className="map-monster-hit" aria-label={label} title={label}
              tabIndex={focusable ? 0 : -1} onClick={onPick} />
    </div>
  );
}

/** "Poring ×2, Fabre" */
function roster(names: string[]): string {
  const count = new Map<string, number>();
  names.forEach((name) => count.set(name, (count.get(name) ?? 0) + 1));
  return [...count].map(([name, times]) => (times > 1 ? `${name} ×${times}` : name)).join(", ");
}

/** What shows over the picked group, following it */
function GroupPopup({ strolls, rect, names, armed, onHunt }: {
  strolls: Stroll[]; rect: MapRect; names: string; armed: boolean; onHunt: () => void;
}) {
  const element = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const node = element.current;
      const drawn = strolls.flatMap((stroll) => (stroll.at ? [stroll.at] : []));
      if (!node || !drawn.length) return;
      // above the group's middle, kept inside the frame
      const half = node.offsetWidth / 2 + 4;
      const x = drawn.reduce((sum, [each]) => sum + each, 0) / drawn.length;
      const y = Math.min(...drawn.map(([, each]) => each));
      node.style.left = `${Math.max(half, Math.min(rect.frameWidth - half, x))}px`;
      node.style.top = `${Math.max(node.offsetHeight + 4, Math.min(rect.frameHeight - 4, y - 6))}px`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [strolls, rect]);

  return (
    <div ref={element} className="map-group" onClick={(event) => event.stopPropagation()}>
      <small>{names}</small>
      {!armed && <small className="hunt-warning" role="status">No weapon equipped</small>}
      <button type="button" className="pill hunt-button" onClick={onHunt} disabled={!armed}>
        <Swords size={16} aria-hidden />Hunt
      </button>
    </div>
  );
}

export interface SpotsProps {
  monsters: MapMonster[];
  spots: MonsterSpot[];
  selected: string | null;
  armed: boolean;
  onSelect: (spotId: string) => void;
  onHunt: (spotId: string) => void;
}

export function MapMonsters({ monsters, spots, selected, armed, onSelect, onHunt, spriteScale, grid, rect, scale }:
  Shared & SpotsProps & { spriteScale: number }) {
  const groups = useMemo(() => spots.map((spot) => ({ spot, strolls: gather(grid, spot, monsters) })), [spots, grid, monsters]);
  const free = useMemo(() => new Set(grid.tiles.map(tileKey)), [grid]);
  const chosen = groups.find((group) => group.spot.id === selected);
  return (
    <>
      {groups.map(({ spot, strolls }) => strolls.map((stroll, index) => (
        <Stroller key={`${spot.id}-${index}`} stroll={stroll} free={free} grid={grid} rect={rect} scale={scale}
                  size={spriteScale * scale} selected={spot.id === selected} focusable={index === 0}
                  label={`Monsters: ${roster(spot.monsters)}`} onPick={() => onSelect(spot.id)} />
      )))}
      {chosen && <GroupPopup strolls={chosen.strolls} rect={rect} names={roster(chosen.spot.monsters)} armed={armed}
                             onHunt={() => onHunt(chosen.spot.id)} />}
    </>
  );
}
