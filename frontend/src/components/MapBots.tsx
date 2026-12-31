import { useEffect, useMemo, useRef } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import { besideTile, findPath, sameTile, stepLength, tileKey, type Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { MapGrid } from "../types";
import type { MapRect } from "./MapWalkLayer";
import { SIT_CLIP, STAND_CLIP } from "./SheetSprite";
import { heading, SECONDS_PER_TILE } from "./useWalker";

// Characters that only bring the maps to life, looking like other players: they stroll, sit down, chat with the NPCs
// and come and go through the ways to other maps. They exist only in this browser: nothing can be done with them and the
// server knows nothing about them.

/** Where only Novices are seen: the Academy, the island before it and its training grounds. Elsewhere, any class. */
const NOVICE_MAPS = ["novice_island", "novice_academy_1f", "novice_academy_2f", "training_field", "training_field_2"];
const CLASSES = ["novice", "swordman", "mage", "archer", "acolyte", "thief", "merchant"];
const HAIRS = 32; // head sheets 1..32 exist for both genders
const HAT_SHARE = 0.35; // of the Novices wear the Freshman Hat
const NEAR = 9; // tiles of one stroll: short ones keep the path search cheap on the big maps
/** NPCs with more people around them: how many of their own, on top of the map's */
const CROWDS: Record<string, number> = { Hostess: 6, Trainer: 6 };
const CROWD_REACH = 5; // tiles from their NPC

interface Bot {
  sheet: string;
  mode: "rest" | "walk" | "sit" | "talk" | "gone";
  tile: Tile;
  facing: string;
  straight?: string;
  path: Tile[] | null;
  times: number[];
  started: number;
  until: number; // end of the rest, sitting, chat or absence (performance.now)
  /** what it does on arriving */
  then: "rest" | "sit" | "talk" | "gone";
  /** the NPC it walks up to */
  npc?: Tile;
  /** the NPC whose surroundings it never leaves */
  home?: Tile;
}

interface World { grid: MapGrid; free: Set<string>; portals: Tile[] }

const between = (low: number, high: number) => low + Math.random() * (high - low);
const anyOf = <T,>(list: T[]): T => list[Math.floor(Math.random() * list.length)];
const after = (now: number, low: number, high: number) => now + 1000 * between(low, high);
const distance = ([a, b]: Tile, [c, d]: Tile) => Math.max(Math.abs(a - c), Math.abs(b - d));

/** A free tile near `from`, not on a way out nor where another bot is or goes. */
function spare({ grid, portals }: World, others: Bot[], from: Tile, reach: number): Tile | null {
  const taken = [...portals, ...others.map((bot) => bot.path?.[bot.path.length - 1] ?? bot.tile)];
  const tiles = grid.tiles.filter((tile) => distance(tile, from) <= reach && !taken.some((other) => sameTile(other, tile)));
  return tiles.length ? anyOf(tiles) : null;
}

/** The places people gather at: the NPCs, the ways out and the arrival point. */
const hubs = ({ grid, portals }: World): Tile[] => [grid.spawn, ...Object.values(grid.npcs), ...portals];

/** A random person: the "body+head" sheet, plus the hat some Novices wear. */
function look(mapId: string, index: number): string {
  const job = NOVICE_MAPS.includes(mapId) ? "novice" : anyOf(CLASSES);
  const gender = index % 2 ? "female" : "male";
  const hat = job === "novice" && Math.random() < HAT_SHARE ? `+freshman_hat_${gender}` : "";
  return `${job}_${gender}+${1 + Math.floor(Math.random() * HAIRS)}_${gender}${hat}`;
}

function arrive(bot: Bot, now: number) {
  bot.mode = bot.then;
  if (bot.then === "sit") bot.until = after(now, 15, 45);
  else if (bot.then === "talk") {
    const turned = heading(bot.tile, bot.npc!, bot.facing);
    bot.facing = turned.facing;
    bot.straight = turned.straight;
    bot.until = after(now, 6, 14);
  } else if (bot.then === "gone") bot.until = after(now, 6, 30);
  else bot.until = after(now, 1, 7);
}

function go(bot: Bot, world: World, to: Tile, then: Bot["then"], now: number) {
  const path = findPath(world.free, bot.tile, to);
  if (!path) { bot.until = after(now, 1, 4); bot.mode = "rest"; return; }
  bot.then = then;
  if (path.length < 2) { arrive(bot, now); return; }
  bot.mode = "walk";
  bot.path = path;
  bot.started = now;
  bot.times = [0];
  for (let i = 1; i < path.length; i++) bot.times.push(bot.times[i - 1] + stepLength(path[i - 1], path[i]) * SECONDS_PER_TILE);
}

/** What a bot does when it is done with what it was doing. */
function decide(bot: Bot, world: World, others: Bot[], now: number) {
  if (bot.mode === "gone") { // somebody comes in
    bot.tile = world.portals.length ? anyOf(world.portals) : world.grid.spawn;
    bot.mode = "rest";
  }
  const roll = Math.random();
  if (bot.home) {
    const beside = besideTile(world.free, bot.home).filter((tile) =>
      !others.some((other) => other !== bot && sameTile(other.path?.[other.path.length - 1] ?? other.tile, tile)));
    if (roll < 0.25 && beside.length) { bot.npc = bot.home; go(bot, world, anyOf(beside), "talk", now); return; }
    const near = spare(world, others, bot.home, CROWD_REACH);
    if (near) go(bot, world, near, roll < 0.5 ? "sit" : "rest", now);
    else bot.until = after(now, 2, 6);
    return;
  }
  const npcs = Object.values(world.grid.npcs).filter((tile) => distance(tile, bot.tile) <= NEAR * 2);
  const exits = world.portals.filter((tile) => distance(tile, bot.tile) <= NEAR * 2);
  if (roll < 0.2 && npcs.length) {
    const npc = anyOf(npcs);
    const busy = others.map((other) => other.path?.[other.path.length - 1] ?? other.tile);
    const beside = besideTile(world.free, npc).filter((tile) => !busy.some((other) => sameTile(other, tile)));
    if (beside.length) { bot.npc = npc; go(bot, world, anyOf(beside), "talk", now); return; }
  }
  if (roll > 0.92 && exits.length) { go(bot, world, anyOf(exits), "gone", now); return; }
  // strolls drift back towards where people gather, so they do not all end up in far corners
  const close = hubs(world).filter((tile) => distance(tile, bot.tile) <= NEAR * 2);
  const centre = close.length && Math.random() < 0.4 ? anyOf(close) : bot.tile;
  const to = spare(world, others, centre, NEAR);
  if (to) go(bot, world, to, roll > 0.2 && roll < 0.38 ? "sit" : "rest", now);
  else bot.until = after(now, 2, 6);
}

/** Where the bot is at `now`, moving it on. */
function advance(bot: Bot, world: World, others: Bot[], now: number): Tile {
  if (bot.mode !== "walk" && now >= bot.until) decide(bot, world, others, now); // may start walking
  const { path, times } = bot;
  if (!path) return bot.tile;
  const elapsed = (now - bot.started) / 1000;
  if (elapsed >= times[times.length - 1]) {
    bot.tile = path[path.length - 1];
    bot.path = null;
    arrive(bot, now);
    return bot.tile;
  }
  let step = 0;
  while (step < path.length - 2 && elapsed >= times[step + 1]) step++;
  const fraction = (elapsed - times[step]) / (times[step + 1] - times[step]);
  const [[fromCol, fromRow], [toCol, toRow]] = [path[step], path[step + 1]];
  const turned = heading(path[step], path[step + 1], bot.facing);
  bot.facing = turned.facing;
  bot.straight = turned.straight;
  return [fromCol + (toCol - fromCol) * fraction, fromRow + (toRow - fromRow) * fraction];
}

/** The people found on arriving: already standing, sitting or chatting, not all lined up at a door. */
function populate(mapId: string, world: World): Bot[] {
  // bigger maps hold more people
  const count = Math.max(4, Math.min(16, Math.round(world.grid.tiles.length / 300) + 2));
  const bots: Bot[] = [];
  const now = performance.now();
  for (let index = 0; index < count; index++) {
    const hub = anyOf(hubs(world));
    const bot: Bot = {
      sheet: look(mapId, index),
      mode: "rest", then: "rest", tile: world.grid.spawn, facing: anyOf(["se", "sw"]), path: null, times: [],
      started: 0, until: after(now, 0.5, 8),
    };
    // half of them around the gathering places, the rest anywhere
    bot.tile = spare(world, bots, hub, index % 2 ? NEAR : Infinity) ?? world.grid.spawn;
    if (index % 4 === 1) { bot.mode = "sit"; bot.until = after(now, 8, 40); }
    bots.push(bot);
  }
  for (const [name, extra] of Object.entries(CROWDS)) {
    const home = world.grid.npcs[name];
    if (!home) continue;
    for (let index = 0; index < extra; index++) {
      const bot: Bot = {
        sheet: look(mapId, index),
        mode: index % 3 === 1 ? "sit" : "rest", then: "rest", tile: home, facing: anyOf(["se", "sw"]), path: null,
        times: [], started: 0, until: after(now, 1, 20), home,
      };
      bot.tile = spare(world, bots, home, CROWD_REACH) ?? home;
      bots.push(bot);
    }
  }
  return bots;
}

/** Each map keeps its people while the game is open, so coming back does not build new sprites. */
const casts = new Map<string, Bot[]>();

interface Shared { rect: MapRect; scale: number; spriteScale: number }

function Passerby({ bot, world, others, rect, scale, spriteScale }: Shared & { bot: Bot; world: World; others: Bot[] }) {
  const element = useRef<HTMLDivElement>(null);
  const chat = useRef<HTMLElement>(null);
  const sheet = useSheet(bot.sheet);

  // moved and animated by hand, like the character
  useEffect(() => {
    if (!sheet) return;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const node = element.current;
      if (!node) return;
      const now = performance.now();
      const [col, row] = advance(bot, world, others, now);
      node.style.display = bot.mode === "gone" ? "none" : "";
      const walk = sheet.clips[`walk_${bot.straight}`] ? bot.straight : bot.facing;
      const stand = `stand_${bot.straight ?? bot.facing}`;
      const name = bot.mode === "walk" ? `walk_${walk}` : bot.mode === "sit" ? SIT_CLIP : sheet.clips[stand] ? stand : STAND_CLIP;
      const clip = sheet.clips[name] ?? Object.values(sheet.clips)[0];
      const index = Math.floor((now / 1000) * clip.fps) % clip.frames;
      const size = spriteScale * scale;
      const [x, y] = tileToPixel(col, row, world.grid);
      node.style.left = `${rect.left + x * scale - sheet.anchor_x * size}px`;
      node.style.top = `${rect.top + y * scale - sheet.anchor_y * size}px`;
      node.style.width = `${sheet.frame_w * size}px`;
      node.style.height = `${sheet.frame_h * size}px`;
      node.style.backgroundSize = `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`;
      node.style.backgroundPosition = `${-index * sheet.frame_w * size}px ${-clip.row * sheet.frame_h * size}px`;
      node.style.imageRendering = size < 1 ? "auto" : "pixelated";
      node.style.zIndex = String(Math.round(y));
      const bubble = chat.current;
      if (!bubble) return;
      bubble.style.display = bot.mode === "talk" ? "" : "none";
      bubble.style.left = `${sheet.anchor_x * size}px`;
      bubble.style.top = `${(clip.box?.[1] ?? 0) * size}px`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, bot, world, others, rect, scale, spriteScale]);

  if (!sheet) return null;
  return (
    <div ref={element} className="map-hero" aria-hidden style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }}>
      <i ref={chat} className="quest-mark dots map-bot-chat"
         style={{ backgroundImage: `url(${assetUrl("effects/emotion_icons/dots_sheet.png")})`, display: "none" }} />
    </div>
  );
}

export function MapBots({ mapId, grid, portals, ...shared }: Shared & { mapId: string; grid: MapGrid; portals: Tile[] }) {
  const key = portals.map(tileKey).join(";");
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const world = useMemo<World>(() => ({ grid, free: new Set(grid.tiles.map(tileKey)), portals }), [grid, key]);
  const bots = useMemo(() => {
    let cast = casts.get(mapId);
    if (!cast) casts.set(mapId, (cast = populate(mapId, world)));
    return cast;
  }, [mapId, world]);
  return <>{bots.map((bot, index) => <Passerby key={`${mapId}-${index}`} bot={bot} world={world} others={bots} {...shared} />)}</>;
}
