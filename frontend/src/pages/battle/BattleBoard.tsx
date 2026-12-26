import { Maximize2, Minus, Plus } from "lucide-react";
import { memo, useEffect, useLayoutEffect, useRef, useState } from "react";
import { assetUrl } from "../../lib/format";
import { loadImage } from "../../lib/sheets";
import { drawLoop, drawSkillEffect, drawStill, drawTravel, skillEffect } from "../../lib/skillEffects";
import type { BattleUnit, BoardConfig, SheetData } from "../../types";
import {
  boardPosition, currentFrame, headHeight, insideBoard, pixelToTile, popupPose, tileToPixel, type BattleModel, type VisualUnit,
} from "./model";

const FPS = 30; // the board redraws ~30 times a second (sprites run at 6-12 fps; the walk is interpolated)
const DEPTH = 26; // how thick the slab of the floor looks, in board pixels
const HP_BAR = { width: 46, height: 6, gap: 5 }; // over each unit's head, in board pixels

const COLORS = {
  floor: ["#7fb042", "#77a73c"], light: "rgba(222,245,150,0.25)", dark: "rgba(38,70,18,0.3)",
  blade: "rgba(63,104,30,0.6)", bladeLit: "rgba(190,224,110,0.6)", flower: "#fff6c8", lip: "#5f9430",
  sideLeft: "#7a5530", sideRight: "#5e4024", pebble: "rgba(214,176,128,0.35)", seam: "rgba(30,40,10,0.6)",
  reach: "rgba(255,226,90,0.55)", reachLine: "#fff3b0", path: "rgba(47,122,214,0.85)", pathLine: "#cfe6ff",
  invalid: "rgba(192,69,60,0.7)", invalidLine: "#ffc4bd", attack: "rgba(222,66,66,0.72)", attackLine: "#ffd0c8",
  self: "rgba(58,132,226,0.72)", selfLine: "#cfe6ff", heroBase: "#3f8cf0", enemyBase: "#f07a28",
  byPlayer: "#FFFFFF", byEnemy: "#FF1A1A", heroHp: "#4ADE5C", enemyHp: "#F0524F",
};

interface Props {
  board: BoardConfig;
  background: string;
  model: React.MutableRefObject<BattleModel>;
  units: Record<string, BattleUnit>;
  currentUnit: string;
  reachable: Record<string, [number, number][]>;
  attackTiles: [number, number][] | null; // the selected skill's range, or null
  selfCast: boolean; // the selected skill is used on the hero: clicking what is highlighted casts it
  groundCast: boolean; // the selected skill is cast on a free tile (Fire Wall)
  canAct: boolean;
  onTile: (col: number, row: number) => void;
  onEnemy: (unitId: string) => void;
}

/** Top-left corner of the HP bar over a unit standing at (col, row). */
function hpBarCorner([col, row]: [number, number], unit: VisualUnit, sheet: SheetData, board: BoardConfig): [number, number] {
  const [x, y] = tileToPixel(col, row, board);
  return [Math.round(x + unit.offsetX - HP_BAR.width / 2),
    Math.round(Math.max(2, y - headHeight(unit, sheet) - HP_BAR.gap - HP_BAR.height))];
}

/** The tile's outline; `inset` shrinks it towards its centre (the gap between highlighted tiles). */
function diamond(path: Path2D, col: number, row: number, board: BoardConfig, inset = 0) {
  const [x, y] = tileToPixel(col, row, board);
  const hw = board.tile_width / 2 - inset * 2;
  const hh = board.tile_height / 2 - inset;
  path.moveTo(x, y - hh); path.lineTo(x + hw, y); path.lineTo(x, y + hh); path.lineTo(x - hw, y); path.closePath();
}

function polygon(points: [number, number][]) {
  const path = new Path2D();
  points.forEach(([x, y], index) => (index ? path.lineTo(x, y) : path.moveTo(x, y)));
  path.closePath();
  return path;
}

/** The floor as a raised slab of grass over earth, two tones of tiles, built once per board (drawn every frame). */
function buildFloor(board: BoardConfig) {
  const tiles = [new Path2D(), new Path2D()];
  const light = new Path2D(); const dark = new Path2D();
  const blades = new Path2D(); const bladesLit = new Path2D(); const flowers = new Path2D();
  const hw = board.tile_width / 2;
  const hh = board.tile_height / 2;
  for (let row = 0; row < board.rows; row++) for (let col = 0; col < board.columns; col++) {
    diamond(tiles[(col + row) % 2], col, row, board);
    const [x, y] = tileToPixel(col, row, board);
    // a bevel: lit on the two upper sides, shaded on the lower ones
    light.moveTo(x - hw + 4, y); light.lineTo(x, y - hh + 2); light.lineTo(x + hw - 4, y);
    dark.moveTo(x - hw + 4, y); dark.lineTo(x, y + hh - 2); dark.lineTo(x + hw - 4, y);
    // tufts of grass, the same ones every time
    for (let n = 0; n < 2; n++) {
      const seed = (col * 37 + row * 91 + n * 53) % 101;
      const gx = x + ((seed % 11) - 5) * 5;
      const gy = y + (((seed >> 2) % 7) - 3) * 3;
      const tuft = seed % 3 ? blades : bladesLit;
      tuft.moveTo(gx - 4, gy - 4); tuft.lineTo(gx - 1, gy + 1); tuft.lineTo(gx, gy - 6); tuft.moveTo(gx - 1, gy + 1); tuft.lineTo(gx + 3, gy - 4);
    }
    const seed = (col * 53 + row * 29) % 23; // a small flower on a few tiles
    if (seed < 1) {
      const fx = x + (seed - 1) * 14; const fy = y + (seed % 2) * 8 - 4;
      flowers.moveTo(fx + 2, fy); flowers.arc(fx, fy, 2, 0, Math.PI * 2);
    }
  }
  const [lastCol, lastRow] = [board.columns - 1, board.rows - 1];
  const [tx, ty] = tileToPixel(0, 0, board); const [rx, ry] = tileToPixel(lastCol, 0, board);
  const [bx, by] = tileToPixel(lastCol, lastRow, board); const [lx, ly] = tileToPixel(0, lastRow, board);
  const top: [number, number] = [tx, ty - hh]; const right: [number, number] = [rx + hw, ry];
  const bottom: [number, number] = [bx, by + hh]; const left: [number, number] = [lx - hw, ly];
  const down = ([x, y]: [number, number], by = DEPTH): [number, number] => [x, y + by];
  const sideLeft = polygon([left, bottom, down(bottom), down(left)]);
  const sideRight = polygon([bottom, right, down(right), down(bottom)]);
  // on the two visible sides: stones in the earth, and the grass hanging over the edge
  const pebbles = new Path2D(); const lip = new Path2D();
  const hang = (from: [number, number], to: [number, number], steps: number) => {
    const at = (t: number): [number, number] => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
    lip.moveTo(from[0], from[1]); lip.lineTo(to[0], to[1]);
    for (let step = steps; step > 0; step--) {
      const [x, y] = at((step - 0.5) / steps);
      lip.lineTo(x, y + 5 + ((step * 7) % 3));
      const [ex, ey] = at((step - 1) / steps);
      lip.lineTo(ex, ey + 2);
    }
    lip.closePath();
    for (let step = 0; step < steps; step += 5) {
      const [x, y] = at((step + 0.5) / steps);
      const py = y + 15 + ((step * 5) % 7);
      pebbles.moveTo(x + 4, py); pebbles.ellipse(x, py, 4, 2.5, 0, 0, Math.PI * 2);
    }
  };
  hang(left, bottom, board.columns * 2);
  hang(bottom, right, board.rows * 2);
  return {
    tiles, light, dark, blades, bladesLit, flowers, sideLeft, sideRight, pebbles, lip,
    outline: polygon([top, right, bottom, left]),
    shadow: polygon([down(left, DEPTH), down(top, DEPTH), down(right, DEPTH), down(bottom, DEPTH + 18)]),
    center: [(left[0] + right[0]) / 2, (top[1] + bottom[1]) / 2] as [number, number],
  };
}

/** The battlefield on a canvas: it keeps its 1100x700 coordinates and scales to the width it is given, so the same
 *  board fits a desktop and a phone. Taps are mapped back to board coordinates. */
function BattleBoardView(props: Props) {
  const { board } = props;
  const canvas = useRef<HTMLCanvasElement>(null);
  const live = useRef(props); // the drawing loop always reads the latest props without restarting
  live.current = props;
  const hover = useRef<[number, number] | null>(null);
  const floor = useRef<ReturnType<typeof buildFloor> | null>(null);

  useEffect(() => { floor.current = buildFloor(board); }, [board]);

  // the drawing loop
  useEffect(() => {
    const element = canvas.current!;
    const context = element.getContext("2d", { alpha: false })!;
    const backgroundImage = loadImage(assetUrl(props.background)!);
    let frame = 0;
    let last = 0;

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.min(Math.round(element.clientWidth * ratio), 3300);
      if (width && element.width !== width) {
        element.width = width;
        element.height = Math.round((width * board.height) / board.width);
      }
    };
    const observer = new ResizeObserver(resize);
    observer.observe(element);
    resize();

    const draw = (time: number) => {
      frame = requestAnimationFrame(draw);
      if (time - last < 1000 / FPS - 2) return;
      last = time;
      const p = live.current;
      const scale = element.width / board.width;
      const now = performance.now();
      context.setTransform(scale, 0, 0, scale, 0, 0);
      context.imageSmoothingEnabled = scale < 1; // pixel art stays sharp when it is enlarged, smooth when it shrinks

      if (backgroundImage.complete && backgroundImage.naturalWidth) {
        context.imageSmoothingEnabled = true;
        context.drawImage(backgroundImage, 0, 0, board.width, board.height);
        context.imageSmoothingEnabled = scale < 1;
      } else {
        context.clearRect(0, 0, board.width, board.height); // the board's themed background shows through
      }

      const shapes = floor.current;
      if (shapes) {
        // the scenery steps back: darker towards the edges, a warm light on the floor
        const [cx, cy] = shapes.center;
        const shade = context.createRadialGradient(cx, cy, 220, cx, cy, 680);
        shade.addColorStop(0, "rgba(12,10,20,0.18)");
        shade.addColorStop(1, "rgba(12,10,20,0.6)");
        context.fillStyle = shade; context.fillRect(0, 0, board.width, board.height);
        context.fillStyle = "rgba(0,0,0,0.4)"; context.fill(shapes.shadow);
        context.fillStyle = COLORS.sideLeft; context.fill(shapes.sideLeft);
        context.fillStyle = COLORS.sideRight; context.fill(shapes.sideRight);
        context.fillStyle = COLORS.pebble; context.fill(shapes.pebbles);
        shapes.tiles.forEach((path, tone) => { context.fillStyle = COLORS.floor[tone]; context.fill(path); });
        context.lineWidth = 1.5;
        context.strokeStyle = COLORS.blade; context.stroke(shapes.blades);
        context.strokeStyle = COLORS.bladeLit; context.stroke(shapes.bladesLit);
        context.fillStyle = COLORS.flower; context.fill(shapes.flowers);
        context.fillStyle = COLORS.lip; context.fill(shapes.lip);
        context.lineWidth = 2;
        context.strokeStyle = COLORS.light; context.stroke(shapes.light);
        context.strokeStyle = COLORS.dark; context.stroke(shapes.dark);
        context.strokeStyle = COLORS.seam; context.stroke(shapes.outline);
      }

      // highlighted tiles: solid, with a gap between neighbours
      const tint = (tiles: [number, number][], color: string, line: string) => {
        const path = new Path2D();
        for (const [col, row] of tiles) diamond(path, col, row, board, 3);
        context.fillStyle = color; context.fill(path);
        context.strokeStyle = line; context.lineWidth = 1.5; context.stroke(path);
      };
      if (board.blocked_tiles.length) tint(board.blocked_tiles, COLORS.invalid, COLORS.invalidLine);
      // on the hero's turn: the selected skill's reach, or everywhere the hero can walk and the way to the hovered tile
      const hovered = hover.current;
      if (p.canAct && p.attackTiles) {
        tint(p.attackTiles, p.selfCast ? COLORS.self : COLORS.attack, p.selfCast ? COLORS.selfLine : COLORS.attackLine);
      } else if (p.canAct) {
        tint(Object.keys(p.reachable).map((key) => key.split(",").map(Number) as [number, number]), COLORS.reach, COLORS.reachLine);
        const unit = p.units[p.currentUnit];
        if (unit && hovered && (hovered[0] !== unit.col || hovered[1] !== unit.row)) {
          const path = p.reachable[`${hovered[0]},${hovered[1]}`];
          if (path) tint(path, COLORS.path, COLORS.pathLine);
          else tint([hovered], COLORS.invalid, COLORS.invalidLine);
        }
      }

      // what stays on the ground, under the sprites: Fire Wall tiles and the hero's Safety Wall
      const wall = skillEffect("fire_wall_loop");
      if (wall) {
        for (const [col, row] of [...p.model.current.walls].sort((a, b) => a[0] + a[1] - b[0] - b[1])) {
          const [x, y] = tileToPixel(col, row, board);
          drawLoop(context, wall, x, y, now / 1000 + (col * 7 + row * 3) / 20);
        }
      }
      const pillar = skillEffect("safety_wall_loop");
      if (pillar) {
        for (const unit of Object.values(p.model.current.units)) {
          if (!p.units[unit.id]?.effects?.["Safety Wall"]) continue;
          const [x, y] = tileToPixel(...boardPosition(unit, now), board);
          drawLoop(context, pillar, x, y, now / 1000, 0.5);
        }
      }

      // sprites, farthest first (the last ones end up on top)
      const visuals = Object.values(p.model.current.units)
        .map((unit) => ({ unit, pos: boardPosition(unit, now) }))
        .sort((a, b) => a.pos[0] + a.pos[1] - (b.pos[0] + b.pos[1]));
      // each living unit stands on a base of its side's colour, all of them under all the sprites
      for (const { unit, pos } of visuals) {
        if (!((p.units[unit.id]?.hp ?? 0) > 0)) continue;
        const color = unit.team === "enemy" ? COLORS.enemyBase : COLORS.heroBase;
        const base = new Path2D();
        diamond(base, pos[0], pos[1], board, 4);
        context.globalAlpha = 0.45; context.fillStyle = color; context.fill(base);
        // the one playing, in a party, gets a white rim
        context.globalAlpha = 1; context.strokeStyle = unit.id === p.currentUnit && unit.team !== "enemy" ? "#fff" : color;
        context.lineWidth = 3; context.stroke(base);
      }
      for (const { unit, pos } of visuals) {
        const sheet = p.model.current.sheets[unit.sheet];
        if (!sheet) continue;
        const image = loadImage(assetUrl(sheet.src)!);
        if (!image.complete || !image.naturalWidth) continue;
        const [x, y] = tileToPixel(pos[0], pos[1], board);
        const [row, col] = currentFrame(unit, sheet, now);
        context.drawImage(image, col * sheet.frame_w, row * sheet.frame_h, sheet.frame_w, sheet.frame_h,
          Math.round(x - sheet.anchor_x + unit.offsetX), Math.round(y - sheet.anchor_y + unit.offsetY),
          sheet.frame_w, sheet.frame_h);
      }

      // frozen monsters stay in their ice until the turn they lose
      const ice = skillEffect("frost_diver");
      if (ice) {
        for (const unit of Object.values(p.model.current.units)) {
          if (!p.units[unit.id]?.effects?.["Frost Diver"] || (p.units[unit.id]?.hp ?? 0) <= 0) continue;
          if (p.model.current.effects.some((e) => e.effect === "frost_diver" && e.unit === unit.id && now - e.started < 1600)) continue;
          const [x, y] = tileToPixel(...boardPosition(unit, now), board);
          drawStill(context, ice, x, y, 25, 0.6);
        }
      }

      // HP bars over the heads. They never block a click: it is resolved from the sprites first, and a bar only adds to its owner
      for (const { unit, pos } of visuals) {
        const state = p.units[unit.id];
        const sheet = p.model.current.sheets[unit.sheet];
        if (!state || !sheet || state.hp <= 0 || !state.max_hp) continue;
        const [left, top] = hpBarCorner(pos, unit, sheet, board);
        context.fillStyle = "rgba(0,0,0,0.75)";
        context.fillRect(left - 1, top - 1, HP_BAR.width + 2, HP_BAR.height + 2);
        context.fillStyle = unit.team === "enemy" ? COLORS.enemyHp : COLORS.heroHp;
        context.fillRect(left, top, Math.max(1, Math.round(HP_BAR.width * Math.min(1, state.hp / state.max_hp))), HP_BAR.height);
      }

      // skill effects, over the unit they belong to
      for (const cast of p.model.current.effects) {
        const effect = skillEffect(cast.effect);
        if (!effect) continue;
        const unit = p.model.current.units[cast.unit];
        const [x, y] = tileToPixel(...(unit ? boardPosition(unit, now) : [cast.col, cast.row] as [number, number]), board);
        const from = cast.from ? p.model.current.units[cast.from] : undefined;
        if (from) {
          const [fx, fy] = tileToPixel(...boardPosition(from, now), board);
          drawTravel(context, effect, cast.effect, fx, fy, x, y, (now - cast.started) / 1000);
        } else drawSkillEffect(context, effect, x, y, (now - cast.started) / 1000);
      }

      // floating damage numbers, above every sprite
      context.font = "bold 26px 'Segoe UI', system-ui, sans-serif";
      context.textAlign = "center";
      context.lineJoin = "round";
      for (const popup of p.model.current.popups) {
        const pose = popupPose(popup, now);
        if (!pose) continue;
        const [x, y] = tileToPixel(popup.col, popup.row, board);
        context.globalAlpha = pose[2];
        context.strokeStyle = "#000"; context.lineWidth = 4;
        const px = x + pose[0];
        const py = y - popup.head + pose[1];
        const label = popup.blocked ? "Block" : popup.miss ? "Miss" : popup.critical ? `${popup.amount}!` : String(popup.amount);
        context.strokeText(label, px, py);
        context.fillStyle = popup.fromPlayer ? COLORS.byPlayer : COLORS.byEnemy;
        context.fillText(label, px, py);
        context.globalAlpha = 1;
      }
    };
    frame = requestAnimationFrame(draw);
    return () => { cancelAnimationFrame(frame); observer.disconnect(); };
  }, [board, props.background]); // eslint-disable-line react-hooks/exhaustive-deps

  const toBoard = (event: React.PointerEvent | React.MouseEvent): [number, number] => {
    const rect = canvas.current!.getBoundingClientRect();
    return [((event.clientX - rect.left) / rect.width) * board.width, ((event.clientY - rect.top) / rect.height) * board.height];
  };

  const onMove = (event: React.PointerEvent) => {
    if (event.pointerType === "touch") return; // a finger has no hover: its preview comes from the first tap
    const [x, y] = toBoard(event);
    const tile = pixelToTile(x, y, board);
    hover.current = insideBoard(tile[0], tile[1], board) ? tile : null;
  };

  const onClick = (event: React.MouseEvent) => {
    const p = props;
    if (!p.canAct) return;
    const [x, y] = toBoard(event);
    if (p.attackTiles && p.groundCast) {
      const tile = pixelToTile(x, y, board);
      if (p.attackTiles.some(([c, r]) => c === tile[0] && r === tile[1])) p.onEnemy(`${tile[0]},${tile[1]}`);
      return;
    }
    if (p.attackTiles && p.selfCast) {
      const inReach = ([col, row]: [number, number]) => p.attackTiles!.some(([c, r]) => c === col && r === row);
      const tile = pixelToTile(x, y, board);
      // the hero's sprite stands above its tile: a click on the body counts too
      const hero = p.units[p.currentUnit];
      const [hx, hy] = tileToPixel(hero.col, hero.row, board);
      const onBody = Math.abs(x - hx) <= board.tile_width / 2 && y <= hy && y >= hy - board.tile_height * 2;
      if (onBody || inReach(tile)) p.onEnemy(p.currentUnit);
      return;
    }
    if (p.attackTiles) { // a skill is selected: clicking a monster attacks it (the topmost sprite wins)
      const now = performance.now();
      const candidates = Object.values(p.model.current.units)
        .filter((unit) => unit.team === "enemy" && (p.units[unit.id]?.hp ?? 0) > 0)
        .sort((a, b) => { const pa = boardPosition(a, now); const pb = boardPosition(b, now); return pb[0] + pb[1] - (pa[0] + pa[1]); });
      for (const unit of candidates) {
        const sheet = p.model.current.sheets[unit.sheet];
        if (!sheet) continue;
        const [cx, cy] = tileToPixel(...boardPosition(unit, now), board);
        const left = cx - sheet.anchor_x + unit.offsetX;
        const top = cy - sheet.anchor_y + unit.offsetY;
        if (x >= left && x <= left + sheet.frame_w && y >= top && y <= top + sheet.frame_h) return p.onEnemy(unit.id);
      }
      // no sprite there: a tap on a monster's HP bar (with a margin for a finger) counts as a tap on the monster
      for (const unit of candidates) {
        const sheet = p.model.current.sheets[unit.sheet];
        if (!sheet) continue;
        const [left, top] = hpBarCorner(boardPosition(unit, now), unit, sheet, board);
        if (x >= left - 6 && x <= left + HP_BAR.width + 6 && y >= top - 8 && y <= top + HP_BAR.height + 8) return p.onEnemy(unit.id);
      }
      return;
    }
    const tile = pixelToTile(x, y, board);
    if (!insideBoard(tile[0], tile[1], board)) return;
    // on a touch screen the first tap shows the path and the second one walks it (there is no hover to preview it). A finger
    // is not precise, so a second tap close to the previewed tile (not only exactly on it) confirms the walk; a pen or a
    // mouse walks at once because it can hover
    const touch = (event.nativeEvent as PointerEvent).pointerType === "touch";
    if (touch) {
      const preview = hover.current;
      const [px, py] = preview ? tileToPixel(preview[0], preview[1], board) : [0, 0];
      const near = !!preview && Math.hypot(x - px, (y - py) * 2) <= board.tile_width * 0.75;
      if (!near) { hover.current = tile; return; }
      hover.current = null;
      p.onTile(preview![0], preview![1]);
      return;
    }
    p.onTile(tile[0], tile[1]);
  };

  return (
    <canvas ref={canvas} className="board-canvas" width={board.width} height={board.height}
            style={{ aspectRatio: `${board.width} / ${board.height}` }}
            onPointerMove={onMove} onPointerLeave={(event) => { if (event.pointerType !== "touch") hover.current = null; }} onClick={onClick} />
  );
}

const MAX_ZOOM = 3;

/** The board with zoom controls: + / - / reset buttons and a two-finger pinch. The canvas is widened inside a scrolling window
 *  (so a phone can see the tiles larger and drag around); zooming keeps the middle of the view where it was. On a screen held
 *  upright the window is tall (global.css): the board fills its height, cut at the sides, and only the player moves the view;
 *  zooming out reaches the whole board again. */
function ZoomableBoard(props: Props) {
  const [zoom, setZoom] = useState(1); // times the default size
  const [fill, setFill] = useState(1); // how many times wider than the window the board is by default: 1 in a board-shaped one
  const minZoom = 1 / fill;
  const clampZoom = (value: number) => Math.max(minZoom, Math.min(MAX_ZOOM, value));
  const scroller = useRef<HTMLDivElement>(null);
  const anchor = useRef<[number, number]>([0.5, 0.5]); // the point of the board (0-1) kept at the center while zooming
  const pinch = useRef<{ distance: number; zoom: number } | null>(null);

  const zoomTo = (value: number) => {
    const element = scroller.current;
    if (element) anchor.current = [
      (element.scrollLeft + element.clientWidth / 2) / element.scrollWidth,
      (element.scrollTop + element.clientHeight / 2) / element.scrollHeight,
    ];
    setZoom(clampZoom(value));
  };
  useLayoutEffect(() => {
    const element = scroller.current;
    if (!element) return;
    element.scrollLeft = anchor.current[0] * element.scrollWidth - element.clientWidth / 2;
    element.scrollTop = anchor.current[1] * element.scrollHeight - element.clientHeight / 2;
  }, [zoom]);

  useLayoutEffect(() => {
    const element = scroller.current!;
    const { width, height } = props.board;
    const measure = () => {
      if (element.offsetWidth) setFill(Math.max(1, (element.offsetHeight * width) / height / element.offsetWidth));
    };
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    measure();
    return () => observer.disconnect();
  }, [props.board]);

  const distance = (touches: React.TouchList) => Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY);
  const onTouchStart = (event: React.TouchEvent) => {
    if (event.touches.length === 2) pinch.current = { distance: distance(event.touches), zoom };
  };
  const onTouchMove = (event: React.TouchEvent) => {
    if (event.touches.length !== 2 || !pinch.current) return;
    zoomTo(pinch.current.zoom * (distance(event.touches) / pinch.current.distance));
  };
  const onTouchEnd = (event: React.TouchEvent) => { if (event.touches.length < 2) pinch.current = null; };

  return (
    <>
      <div className="board-scroll" ref={scroller} onTouchStart={onTouchStart} onTouchMove={onTouchMove} onTouchEnd={onTouchEnd}>
        <div className="board-zoomed" style={{ width: `${fill * zoom * 100}%` }}><BattleBoardView {...props} /></div>
      </div>
      <div className="board-zoom">
        <button type="button" aria-label="Zoom in" title="Zoom in" disabled={zoom >= MAX_ZOOM} onClick={() => zoomTo(zoom * 1.4)}><Plus size={18} /></button>
        <button type="button" aria-label="Zoom out" title="Zoom out" disabled={zoom <= minZoom} onClick={() => zoomTo(zoom / 1.4)}><Minus size={18} /></button>
        <button type="button" aria-label="Reset zoom" title="Reset zoom" disabled={zoom === 1} onClick={() => zoomTo(1)}><Maximize2 size={16} /></button>
      </div>
    </>
  );
}

export const BattleBoard = memo(ZoomableBoard);
