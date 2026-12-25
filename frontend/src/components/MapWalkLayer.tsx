import { useEffect, useRef } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import type { Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { Character, MapGrid, MapMonster, Npc } from "../types";
import { MapMonsters } from "./MapMonsters";
import { SIT_CLIP, STAND_CLIP } from "./SheetSprite";
import type { Walker } from "./useWalker";
import { WarpPortal } from "./WarpPortal";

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
  /** the ways to other maps */
  portals: { id: number; name: string; tile: Tile }[];
  onPortal: (tile: Tile) => void;
  monsters: MapMonster[];
  /** the walkable tile under the mouse, or tapped once on a touch screen */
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

/** The pointed tile, the NPCs, the monsters and the character, over the town map. */
export function MapWalkLayer({ grid, rect, walker, character, npcs, monsters, preview, onNpc, portals, onPortal }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const hero = useRef<HTMLDivElement>(null);
  const sheet = useSheet(character.sheet);
  const scale = rect.width / grid.width; // screen pixels per stage pixel

  useEffect(() => {
    const element = canvas.current!;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const [width, height] = [Math.round(rect.frameWidth * ratio), Math.round(rect.frameHeight * ratio)];
    if (element.width !== width || element.height !== height) [element.width, element.height] = [width, height];
    const context = element.getContext("2d")!;
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.clearRect(0, 0, width, height);
    context.setTransform(ratio * scale, 0, 0, ratio * scale, ratio * rect.left, ratio * rect.top);

    // only the tile being aimed at is marked
    if (preview) {
      const path = new Path2D();
      diamond(path, preview, grid);
      context.fillStyle = "rgba(60,220,90,0.45)";
      context.fill(path);
    }
  }, [grid, rect, scale, preview]);

  // the character: moved and animated by hand, so walking does not re-render the page
  useEffect(() => {
    if (!sheet) return;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const element = hero.current;
      if (!element) return;
      const now = walker.pose();
      const walk = sheet.clips[`walk_${now.straight}`] ? now.straight : now.facing;
      const name = now.walking ? `walk_${walk}` : character.sitting ? SIT_CLIP : STAND_CLIP;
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
      {portals.map((portal) => {
        const [x, y] = tileToPixel(portal.tile[0], portal.tile[1], grid);
        return <WarpPortal key={portal.id} name={portal.name} x={rect.left + x * scale} y={rect.top + y * scale} scale={scale}
                           onClick={() => onPortal(portal.tile)} />;
      })}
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
      <MapMonsters monsters={monsters} spriteScale={SPRITE_SCALE} grid={grid} rect={rect} scale={scale} />
      {sheet && (
        <div ref={hero} className="map-hero" role="img" aria-label={character.name}
             style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }} />
      )}
    </>
  );
}
