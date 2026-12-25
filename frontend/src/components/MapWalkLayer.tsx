import { useEffect, useRef } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import { findPath, tileKey, type Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { Character, MapGrid, Npc } from "../types";
import { SIT_CLIP, STAND_CLIP } from "./SheetSprite";
import type { Walker } from "./useWalker";

/** Sprites are drawn at this size on the map's stage, to match its houses and trees. */
const SPRITE_SCALE = 0.55;
/** The Trainer's picture is drawn larger than the other NPCs'. */
const NPC_SCALE: Record<string, number> = { Trainer: 0.9 };
const NPC_FOOT_MARGIN = 4; // empty pixels under the feet in the NPC pictures

/** Where the zoomed map image is inside its frame */
export interface MapRect { left: number; top: number; width: number; height: number; frameWidth: number; frameHeight: number }

interface Props {
  grid: MapGrid;
  rect: MapRect;
  walker: Walker;
  character: Character;
  npcs: Npc[];
  /** the tile under the mouse, or tapped once on a touch screen */
  preview: Tile | null;
  onNpc: (npc: Npc) => void;
}

function diamond(path: Path2D, tile: Tile, grid: MapGrid): void {
  const [x, y] = tileToPixel(tile[0], tile[1], grid);
  const [halfW, halfH] = [grid.tile_width / 2, grid.tile_height / 2];
  path.moveTo(x, y - halfH);
  path.lineTo(x + halfW, y);
  path.lineTo(x, y + halfH);
  path.lineTo(x - halfW, y);
  path.closePath();
}

/** The walkable tiles, the path to the pointed tile, the NPCs and the character, over the town map. */
export function MapWalkLayer({ grid, rect, walker, character, npcs, preview, onNpc }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const hero = useRef<HTMLDivElement>(null);
  const sheet = useSheet(character.sheet);
  const scale = rect.width / grid.width; // screen pixels per stage pixel
  const { walking, free, pose } = walker;

  useEffect(() => {
    const element = canvas.current!;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    element.width = Math.round(rect.frameWidth * ratio);
    element.height = Math.round(rect.frameHeight * ratio);
    const context = element.getContext("2d")!;
    context.setTransform(ratio * scale, 0, 0, ratio * scale, ratio * rect.left, ratio * rect.top);

    const all = new Path2D();
    for (const tile of grid.tiles) diamond(all, tile, grid);
    context.lineWidth = 1;
    context.strokeStyle = "rgba(255,255,255,0.22)";
    context.stroke(all);

    const tint = (tiles: Tile[], color: string) => {
      const path = new Path2D();
      for (const tile of tiles) diamond(path, tile, grid);
      context.fillStyle = color;
      context.fill(path);
    };
    const exits = new Set(Object.values(grid.places).map(tileKey));
    tint(grid.tiles.filter((tile) => exits.has(tileKey(tile))), "rgba(255,200,40,0.45)");
    if (preview && !walking) {
      const now = pose();
      const path = findPath(free, [now.col, now.row], preview);
      tint(path ? path.slice(1) : [preview], path ? "rgba(60,220,90,0.45)" : "rgba(230,60,60,0.45)");
    }
  }, [grid, rect, scale, preview, walking, free, pose]);

  // the character: moved and animated by hand, so walking does not re-render the page
  useEffect(() => {
    if (!sheet) return;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const element = hero.current;
      if (!element) return;
      const now = walker.pose();
      const name = now.walking ? `walk_${now.facing}` : character.sitting ? SIT_CLIP : STAND_CLIP;
      const clip = sheet.clips[name] ?? Object.values(sheet.clips)[0];
      const index = Math.floor((performance.now() / 1000) * clip.fps) % clip.frames;
      const size = SPRITE_SCALE * scale;
      const [x, y] = tileToPixel(now.col, now.row, grid);
      element.style.left = `${rect.left + x * scale - sheet.anchor_x * size}px`;
      element.style.top = `${rect.top + y * scale - sheet.anchor_y * size}px`;
      element.style.width = `${sheet.frame_w * size}px`;
      element.style.height = `${sheet.frame_h * size}px`;
      element.style.backgroundSize = `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`;
      element.style.backgroundPosition = `${-index * sheet.frame_w * size}px ${-clip.row * sheet.frame_h * size}px`;
      element.style.imageRendering = size < 1 ? "auto" : "pixelated";
      element.style.zIndex = String(Math.round(y));
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, grid, rect, scale, walker.pose, character.sitting]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <canvas ref={canvas} className="map-tiles" />
      {npcs.map((npc) => {
        const tile = grid.npcs[npc.name];
        if (!tile) return null;
        const [x, y] = tileToPixel(tile[0], tile[1], grid);
        const size = SPRITE_SCALE * scale * (NPC_SCALE[npc.name] ?? 1);
        return (
          <button key={npc.name} type="button" className="map-npc" title={npc.name}
                  style={{ left: rect.left + x * scale, top: rect.top + y * scale, zIndex: Math.round(y) }}
                  onClick={(event) => { event.stopPropagation(); onNpc(npc); }}>
            <img src={assetUrl(npc.image)} alt={npc.name} draggable={false}
                 style={{ transform: `translate(-50%, calc(-100% + ${NPC_FOOT_MARGIN}px)) scale(${size})`,
                          transformOrigin: `50% calc(100% - ${NPC_FOOT_MARGIN}px)` }} />
            <span>{npc.name}</span>
          </button>
        );
      })}
      {sheet && (
        <div ref={hero} className="map-hero" role="img" aria-label={character.name}
             style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }} />
      )}
    </>
  );
}
