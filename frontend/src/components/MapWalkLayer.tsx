import { useEffect, useMemo, useRef, type CSSProperties } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import type { Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { Character, MapGrid, Npc } from "../types";
import { MapBots } from "./MapBots";
import { MapMonsters, type SpotsProps } from "./MapMonsters";
import { MapParty } from "./MapParty";
import { SIT_CLIP, STAND_CLIP } from "./SheetSprite";
import type { Walker } from "./useWalker";
import { WarpPortal } from "./WarpPortal";

/** Sprites are drawn at this size on the map's stage, to match its houses and trees. */
const SPRITE_SCALE = 0.55;
/** The Trainer's picture is drawn larger than the other NPCs'. */
const NPC_SCALE: Record<string, number> = { Trainer: 0.9 };
const NPC_FOOT_MARGIN = 4; // empty pixels under the feet in the NPC pictures
// animated sheets of 40 frames, 41 px wide, one second a loop (styles in .quest-mark)
// over an NPC without a quest that still has something to do (29 frames, 27 px wide)
const DOTS_ICON = "effects/emotion_icons/dots_sheet.png";
const QUEST_ICONS = { offer: "effects/quest_icons/quest_sheet.png", active: "effects/quest_icons/quest_question_sheet.png" };

/** Where the zoomed map image is inside its frame */
export interface MapRect { left: number; top: number; width: number; height: number; frameWidth: number; frameHeight: number }

interface Props {
  mapId: string;
  grid: MapGrid;
  rect: MapRect;
  walker: Walker;
  character: Character;
  npcs: Npc[];
  /** the ways to other maps */
  portals: { id: number; name: string; tile: Tile }[];
  onPortal: (tile: Tile) => void;
  hunting: SpotsProps;
  onNpc: (npc: Npc) => void;
  /** where the map was last clicked to walk; `at` tells one click from the next */
  clicked: { tile: Tile; at: number } | null;
}

/** The NPCs, the monsters and the character, over the town map. */
export function MapWalkLayer({ mapId, grid, rect, walker, character, npcs, hunting, onNpc, portals, onPortal, clicked }: Props) {
  const hero = useRef<HTMLDivElement>(null);
  const tag = useRef<HTMLSpanElement>(null);
  const sheet = useSheet(character.sheet);
  const scale = rect.width / grid.width; // screen pixels per stage pixel
  const front = useMemo(() => grid.front?.parts.map(([sx, sy, width, height, x, y, depth], index) => {
    const px = (value: number) => `calc(${value} * var(--s))`;
    return <div key={index} className="map-front" style={{
      left: `calc(var(--x) + ${x} * var(--s))`, top: `calc(var(--y) + ${y} * var(--s))`,
      width: px(width), height: px(height), backgroundImage: `url(${assetUrl(grid.front!.image)})`,
      backgroundSize: `${px(grid.front!.size[0])} ${px(grid.front!.size[1])}`,
      backgroundPosition: `${px(-sx)} ${px(-sy)}`, zIndex: depth }} />;
  }), [grid]);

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
      // standing, it keeps looking the way it last walked
      const stand = `stand_${now.straight ?? now.facing}`;
      const name = now.walking ? `walk_${walk}` : character.sitting ? SIT_CLIP : sheet.clips[stand] ? stand : STAND_CLIP;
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
      const label = tag.current;
      if (!label) return;
      // over the head, above anything on the map, so it is found even behind a roof
      label.style.left = `${rect.left + x * scale}px`;
      label.style.top = `${rect.top + y * scale - (sheet.anchor_y - (clip.box?.[1] ?? 0)) * size}px`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, grid, rect, scale, walker.pose, character.sitting]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      {/* placed by CSS variables, so the camera moving does not rebuild hundreds of pieces; `contents` keeps them
          stacking against the character */}
      <div style={{ display: "contents", "--x": `${rect.left}px`, "--y": `${rect.top}px`, "--s": `${scale}px` } as CSSProperties}>
        {front}
      </div>
      {clicked && (() => {
        const [x, y] = tileToPixel(clicked.tile[0], clicked.tile[1], grid);
        const width = Math.max(16, grid.tile_width * scale * 0.5);
        return <span key={clicked.at} className="map-click" aria-hidden
                     style={{ left: rect.left + x * scale, top: rect.top + y * scale, width, height: width / 2 }} />;
      })()}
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
                  style={{ left: rect.left + x * scale, top: rect.top + y * scale, zIndex: Math.round(y), "--size": size } as CSSProperties}
                  onClick={(event) => { event.stopPropagation(); onNpc(npc); }}>
            {/* the picture's height puts the name right above it */}
            <img src={assetUrl(npc.image)} alt={npc.name} draggable={false}
                 onLoad={(event) => event.currentTarget.parentElement!.style.setProperty("--tall", `${event.currentTarget.naturalHeight - NPC_FOOT_MARGIN}`)}
                 style={{ transform: `translate(-50%, calc(-100% + ${NPC_FOOT_MARGIN}px)) scale(${size})`,
                          transformOrigin: `50% calc(100% - ${NPC_FOOT_MARGIN}px)` }} />
            <span>
              {!character.quest_marks[npc.name] && (npc.dialogue || npc.role) && (
                <i className="quest-mark dots" role="img" aria-label="Can be talked to"
                   style={{ backgroundImage: `url(${assetUrl(DOTS_ICON)})` }} />
              )}
              {character.quest_marks[npc.name] && (
                <i className={`quest-mark ${character.quest_marks[npc.name]}`} role="img"
                   aria-label={character.quest_marks[npc.name] === "offer" ? "Has a quest" : "Quest in progress"}
                   style={{ backgroundImage: `url(${assetUrl(QUEST_ICONS[character.quest_marks[npc.name]])})` }} />
              )}
              {npc.name}
            </span>
          </button>
        );
      })}
      <MapBots mapId={mapId} grid={grid} rect={rect} scale={scale} spriteScale={SPRITE_SCALE}
               portals={portals.map((portal) => portal.tile)} />
      <MapParty leader={character} walker={walker} grid={grid} rect={rect} scale={scale} spriteScale={SPRITE_SCALE} />
      <MapMonsters {...hunting} spriteScale={SPRITE_SCALE} grid={grid} rect={rect} scale={scale} />
      {sheet && (
        <div ref={hero} className="map-hero" role="img" aria-label={character.name}
             style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }} />
      )}
      {sheet && <span ref={tag} className="map-hero-name" aria-hidden>{character.name}</span>}
    </>
  );
}
