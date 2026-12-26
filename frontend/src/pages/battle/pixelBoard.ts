/** The battlefield's floor and tile marks as pixel art: painted pixel by pixel at half the board's resolution and
 *  enlarged without smoothing. */
import type { BoardConfig } from "../../types";
import { tileToPixel } from "./model";

export const PIXEL = 2; // board pixels per art pixel
const SIDE = 8;         // height of the earth under the grass, in art pixels

const GRASS = ["#4f8a32", "#5c9a38", "#69a83e", "#7bb847"];
const BLADE_DARK = "#3c7027";
const BLADE_LIT = "#a6d65a";
const GRID = "#2f5a1f";
const EDGE = "#24401a";
const EARTH = ["#6b4626", "#7d542e", "#5a3a20"];
const PEBBLE = "#a98a62";

/** The same "random" number (0-1) for the same place, every time */
const hash = (x: number, y: number) => {
  let n = Math.imul(x, 374761393) ^ Math.imul(y, 668265263);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
};

/** Smooth noise: patches of lighter and darker grass that ignore the tiles */
const patches = (x: number, y: number, size: number) => {
  const gx = Math.floor(x / size), gy = Math.floor(y / size);
  const fx = x / size - gx, fy = y / size - gy;
  const top = hash(gx, gy) * (1 - fx) + hash(gx + 1, gy) * fx;
  const bottom = hash(gx, gy + 1) * (1 - fx) + hash(gx + 1, gy + 1) * fx;
  return top * (1 - fy) + bottom * fy;
};

function canvasOf(width: number, height: number) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  return { canvas, context: canvas.getContext("2d")! };
}

/** The whole floor, as large as the board in art pixels. */
export function buildFloor(board: BoardConfig): HTMLCanvasElement {
  const width = board.width / PIXEL, height = board.height / PIXEL;
  const { canvas, context } = canvasOf(width, height);
  const halfW = board.tile_width / 2, halfH = board.tile_height / 2;
  /** Where an art pixel falls, in tiles (whole numbers are tile centres) */
  const tileAt = (x: number, y: number): [number, number] => {
    const across = ((x + 0.5) * PIXEL - board.origin_x) / halfW;
    const down = ((y + 0.5) * PIXEL - board.origin_y) / halfH;
    return [(across + down) / 2, (down - across) / 2];
  };
  const onGrass = (x: number, y: number) => {
    const [col, row] = tileAt(x, y);
    const ragged = 0.02 + patches(x, y, 5) * 0.14; // the grass spills unevenly past the outer tiles
    return col > -0.5 - ragged && col < board.columns - 0.5 + ragged && row > -0.5 - ragged && row < board.rows - 0.5 + ragged;
  };
  const dot = (x: number, y: number, color: string) => { context.fillStyle = color; context.fillRect(x, y, 1, 1); };

  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    if (onGrass(x, y)) {
      const shade = patches(x, y, 14) * 0.75 + hash(x, y) * 0.35;
      let color = GRASS[Math.min(GRASS.length - 1, Math.floor(shade * GRASS.length))];
      const [col, row] = tileAt(x, y);
      // the grid: only a dotted line between tiles
      const line = Math.min(Math.abs(col - Math.floor(col) - 0.5), Math.abs(row - Math.floor(row) - 0.5));
      if (line < 0.045 && x % 4 < 2) color = GRID;
      if (!onGrass(x, y - 1) || !onGrass(x - 1, y) || !onGrass(x + 1, y)) color = EDGE;
      dot(x, y, color);
      continue;
    }
    // under the grass: the earth seen on the two near sides
    let depth = 1;
    while (depth <= SIDE && !onGrass(x, y - depth)) depth++;
    if (depth > SIDE) continue;
    const hanging = depth <= 1 + Math.floor(hash(x, 7) * 3);
    let color = hanging ? GRASS[0] : EARTH[Math.floor(patches(x, y, 3) * EARTH.length) % EARTH.length];
    if (!hanging && hash(x, y) > 0.96) color = PEBBLE;
    if (depth === SIDE) color = EDGE;
    dot(x, y, color);
  }

  // tufts and flowers on top, away from the edge
  for (let y = 4; y < height - 4; y += 7) for (let x = 4; x < width - 4; x += 9) {
    const px = x + Math.floor(hash(x, y) * 6), py = y + Math.floor(hash(y, x) * 5);
    if (!onGrass(px - 3, py - 3) || !onGrass(px + 3, py + 2)) continue;
    const kind = hash(px, py);
    if (kind < 0.45) {
      for (const [dx, dy] of [[-2, -2], [-1, -1], [0, 0], [0, -1], [0, -2], [0, -3], [1, -1], [2, -2]]) {
        dot(px + dx, py + dy, dy < -1 ? BLADE_LIT : BLADE_DARK);
      }
    } else if (kind > 0.965) {
      const petal = hash(py, px) < 0.5 ? "#fff4d6" : "#f5a9c4";
      for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1]]) dot(px + dx, py + dy, petal);
      dot(px, py, "#f2c230");
    }
  }
  return canvas;
}

/** A mark the size of a tile: "area" is a dithered fill with a solid rim, "base" only the four corners (under a unit) */
const marks = new Map<string, HTMLCanvasElement>();
function mark(board: BoardConfig, color: string, kind: "area" | "base") {
  const key = `${kind}${color}${board.tile_width}`;
  let cached = marks.get(key);
  if (cached) return cached;
  const width = board.tile_width / PIXEL, height = board.tile_height / PIXEL;
  const { canvas, context } = canvasOf(width, height);
  context.fillStyle = color;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const across = Math.abs(x + 0.5 - width / 2) / (width / 2);
    const down = Math.abs(y + 0.5 - height / 2) / (height / 2);
    const reach = across + down; // 1 = the tile's edge
    if (reach > 0.9) continue;
    const rim = reach > 0.74;
    if (kind === "base" ? rim && (across > 0.5 || down > 0.5) : rim || (x + y) % 2 === 0) {
      context.globalAlpha = rim ? 1 : 0.55;
      context.fillRect(x, y, 1, 1);
    }
  }
  marks.set(key, canvas);
  return canvas;
}

export function drawMark(context: CanvasRenderingContext2D, board: BoardConfig, col: number, row: number,
                         color: string, kind: "area" | "base" = "area") {
  const [x, y] = tileToPixel(col, row, board);
  const smoothing = context.imageSmoothingEnabled;
  context.imageSmoothingEnabled = false;
  context.drawImage(mark(board, color, kind), Math.round(x - board.tile_width / 2), Math.round(y - board.tile_height / 2),
    board.tile_width, board.tile_height);
  context.imageSmoothingEnabled = smoothing;
}

/** The scenery picture at the art's resolution, so it has the same pixels as the floor. */
export function pixelate(image: HTMLImageElement, board: BoardConfig): HTMLCanvasElement {
  const { canvas, context } = canvasOf(board.width / PIXEL, board.height / PIXEL);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas;
}
