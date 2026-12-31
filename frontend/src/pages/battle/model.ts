// Drawing model of the battle: where each sprite is and which clip it plays. Pure presentation: every number that
// matters (HP, AP, tiles, damage) comes from the backend; this only animates it.
import type { BoardConfig, BattleUnit, Clip, SheetData } from "../../types";

export const DEFAULT_ANIM = "idle";
export const DEFAULT_FACING = "se";
export const WALK_SECONDS_PER_TILE = 0.35; // keep in sync with core/battle_engine.py (the turn clock budget)

// Floating damage numbers: jump up from the hit unit's head, fall back a little and fade out
export const POPUP_DELAY = 250; // ms after the attack starts (roughly when the blow lands)
export const POPUP_DURATION = 1100;
export const POPUP_JUMP_HEIGHT = 34;
export const POPUP_DRIFT_X = 14;

export interface VisualUnit {
  id: string;
  team: "player" | "enemy";
  sheet: string;
  weapon?: string | null;
  offsetX: number;
  offsetY: number;
  col: number;
  row: number;
  facing: string;
  anim: string;
  animStarted: number; // performance.now() ms
  walkPath: [number, number][] | null;
}

export interface Popup {
  id: number;
  col: number;
  row: number;
  head: number; // pixels from the feet up to the top of the sprite
  amount: number;
  heal?: boolean; // HP given back, not taken
  miss: boolean;
  critical: boolean;
  blocked: boolean; // stopped by a Safety Wall
  fromPlayer: boolean;
  started: number;
}

/** A skill's picture over a unit (lib/skillEffects.ts) */
export interface CastEffect {
  effect: string; // the effect's id (lib/skillEffects.ts)
  unit: string;
  col: number; // where the unit was, in case it leaves the board before the picture ends
  row: number;
  started: number;
  from?: string; // the caster, for what travels from it to `unit` ("_fly" and "_path")
}

export interface BattleModel {
  units: Record<string, VisualUnit>;
  popups: Popup[];
  effects: CastEffect[];
  walls: [number, number][]; // Fire Wall tiles
  sheets: Record<string, SheetData>;
}

export function visualUnit(id: string, unit: BattleUnit): VisualUnit {
  return {
    id, team: unit.team, sheet: unit.sheet, weapon: unit.weapon, offsetX: unit.offset_x, offsetY: unit.offset_y,
    col: unit.col, row: unit.row, facing: unit.facing, anim: unit.hp > 0 ? DEFAULT_ANIM : "dead",
    animStarted: performance.now(), walkPath: null,
  };
}

export function play(unit: VisualUnit, anim: string): void {
  if (unit.anim === "dead") return; // a dead unit no longer changes clips
  unit.anim = anim;
  unit.animStarted = performance.now();
}

export function startWalk(unit: VisualUnit, path: [number, number][], facing: string): void {
  unit.walkPath = path;
  const last = path[path.length - 1];
  [unit.col, unit.row] = last;
  unit.facing = facing;
  play(unit, "walk");
}

export const walkSeconds = (path: unknown[]) => (path.length - 1) * WALK_SECONDS_PER_TILE;

// ---------- geometry ----------
type TileGeometry = Pick<BoardConfig, "origin_x" | "origin_y" | "tile_width" | "tile_height">;

export function tileToPixel(col: number, row: number, board: TileGeometry): [number, number] {
  return [board.origin_x + ((col - row) * board.tile_width) / 2, board.origin_y + ((col + row) * board.tile_height) / 2];
}

export function pixelToTile(x: number, y: number, board: TileGeometry): [number, number] {
  const halfX = (x - board.origin_x) / (board.tile_width / 2); // col - row
  const halfY = (y - board.origin_y) / (board.tile_height / 2); // col + row
  return [Math.round((halfX + halfY) / 2), Math.round((halfY - halfX) / 2)];
}

export const insideBoard = (col: number, row: number, board: BoardConfig) =>
  col >= 0 && col < board.columns && row >= 0 && row < board.rows;

// ---------- animation ----------
interface Pose { col: number; row: number; facing: string }

function facingFor(dc: number, dr: number): string {
  if (Math.abs(dc) >= Math.abs(dr)) return dc > 0 ? "se" : "nw";
  return dr > 0 ? "sw" : "ne";
}

/** Fractional position and facing mid-walk; null when the unit is not walking. */
function walkPose(unit: VisualUnit, now: number): Pose | null {
  const path = unit.walkPath;
  if (unit.anim !== "walk" || !path) return null;
  const progress = Math.max(0, now - unit.animStarted) / 1000 / WALK_SECONDS_PER_TILE;
  const step = Math.floor(progress);
  if (step >= path.length - 1) return null;
  const [fromCol, fromRow] = path[step];
  const [toCol, toRow] = path[step + 1];
  const fraction = progress - step;
  return {
    col: fromCol + (toCol - fromCol) * fraction, row: fromRow + (toRow - fromRow) * fraction,
    facing: facingFor(toCol - fromCol, toRow - fromRow),
  };
}

export function boardPosition(unit: VisualUnit, now: number): [number, number] {
  const pose = walkPose(unit, now);
  return pose ? [pose.col, pose.row] : [unit.col, unit.row];
}

function findClip(sheet: SheetData, anim: string, facing: string): Clip {
  return sheet.clips[`${anim}_${facing}`] ?? sheet.clips[`${DEFAULT_ANIM}_${facing}`] ?? Object.values(sheet.clips)[0];
}

/** Row and column of the current frame in the sheet. */
export function currentFrame(unit: VisualUnit, sheet: SheetData, now: number): [number, number] {
  let { anim, animStarted: started } = unit;
  const pose = walkPose(unit, now);
  const facing = pose?.facing ?? unit.facing ?? DEFAULT_FACING;
  if (anim === "walk" && !pose && unit.walkPath) { // arrived: idle from the moment of arrival
    anim = DEFAULT_ANIM;
    started += walkSeconds(unit.walkPath) * 1000;
  }
  const clip = findClip(sheet, anim, facing);
  const elapsed = Math.max(0, now - started) / 1000;
  const index = Math.floor(elapsed * clip.fps);
  if (clip.loop) return [clip.row, index % clip.frames];
  if (index < clip.frames) return [clip.row, index];
  if (clip.hold_last) return [clip.row, clip.frames - 1];
  const idle = findClip(sheet, DEFAULT_ANIM, facing); // one-shot clip finished: back to idle
  return [idle.row, Math.floor((elapsed - clip.frames / clip.fps) * idle.fps) % idle.frames];
}

/** Pixels from the unit's feet (tile center) up to the top of its idle sprite. */
export function headHeight(unit: VisualUnit, sheet: SheetData): number {
  const clip = findClip(sheet, DEFAULT_ANIM, unit.facing ?? DEFAULT_FACING);
  return sheet.anchor_y - (clip.box ? clip.box[1] : 0) - unit.offsetY;
}

/** dx, dy, opacity relative to the head; null before it shows up and after it is gone. */
export function popupPose(popup: Popup, now: number): [number, number, number] | null {
  const progress = (now - popup.started) / POPUP_DURATION;
  if (progress < 0 || progress >= 1) return null;
  const peak = 0.4;
  const jump = 1 - ((progress - peak) / peak) ** 2; // 0 at the start, 1 at the peak, negative later
  const dy = -POPUP_JUMP_HEIGHT * Math.max(jump, -0.3);
  const opacity = progress < 0.65 ? 1 : Math.max(0, (1 - progress) / 0.35);
  return [POPUP_DRIFT_X * progress, dy, opacity];
}
