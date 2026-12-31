import { useEffect, useRef, useState } from "react";
import { characters } from "../api/endpoints";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";
import { stepLength, tileKey, type Tile } from "../lib/tileWalk";
import { tileToPixel } from "../pages/battle/model";
import type { Character, MapGrid } from "../types";
import type { MapRect } from "./MapWalkLayer";
import { SIT_CLIP, STAND_CLIP } from "./SheetSprite";
import { heading, type Walker } from "./useWalker";

// The party's companions on the town map: they walk in a line behind the character in use, over the very ground it
// walked. Only how the screen looks: the server knows just the leader's map.

const SPACING = 1.1; // straight tile steps between one and the next

/** A spot the leader went through, and the way it was facing there */
interface Point { tile: Tile; facing: string; straight?: string }

/** A first trail, so the companions show up lined up behind the leader and not on top of it. */
function lineUp(free: Set<string>, from: Tile, length: number): Point[] {
  const trail: Point[] = [{ tile: from, facing: "se" }];
  const used = new Set([tileKey(from)]);
  while (trail.length <= length) {
    const [col, row] = trail[trail.length - 1].tile;
    const next = ([[0, -1], [-1, 0], [1, 0], [0, 1]] as Tile[]).map(([dc, dr]): Tile => [col + dc, row + dr])
      .find((tile) => free.has(tileKey(tile)) && !used.has(tileKey(tile)));
    if (!next) break;
    used.add(tileKey(next));
    const turned = heading(next, [col, row], "se");
    trail.push({ tile: next, facing: turned.facing, straight: turned.straight });
  }
  return trail;
}

/** The point `distance` steps back along the trail (its end when it is shorter). */
function behind(trail: Point[], distance: number): Point {
  let left = distance;
  for (let i = 1; i < trail.length; i++) {
    const [from, to] = [trail[i - 1], trail[i]];
    const length = stepLength(from.tile, to.tile);
    if (length >= left) {
      const part = length ? left / length : 0;
      return { ...to, tile: [from.tile[0] + (to.tile[0] - from.tile[0]) * part,
                             from.tile[1] + (to.tile[1] - from.tile[1]) * part] };
    }
    left -= length;
  }
  return trail[trail.length - 1];
}

interface Props {
  leader: Character;
  walker: Walker;
  grid: MapGrid;
  rect: MapRect;
  scale: number;
  spriteScale: number;
}

function Follower({ member, place, sitting, walker, grid, rect, scale, spriteScale }:
  Omit<Props, "leader"> & { member: Character; place: () => Point; sitting: boolean }) {
  const element = useRef<HTMLDivElement>(null);
  const tag = useRef<HTMLSpanElement>(null);
  const sheet = useSheet(member.sheet);

  // moved and animated by hand, like the leader
  useEffect(() => {
    if (!sheet) return;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const node = element.current;
      if (!node) return;
      const at = place();
      const walk = sheet.clips[`walk_${at.straight}`] ? at.straight : at.facing;
      const stand = `stand_${at.straight ?? at.facing}`;
      const name = walker.pose().walking ? `walk_${walk}` : sitting ? SIT_CLIP : sheet.clips[stand] ? stand : STAND_CLIP;
      const clip = sheet.clips[name] ?? Object.values(sheet.clips)[0];
      const index = Math.floor((performance.now() / 1000) * clip.fps) % clip.frames;
      const size = spriteScale * scale;
      const [x, y] = tileToPixel(at.tile[0], at.tile[1], grid);
      node.style.left = `${rect.left + x * scale - sheet.anchor_x * size}px`;
      node.style.top = `${rect.top + y * scale - sheet.anchor_y * size}px`;
      node.style.width = `${sheet.frame_w * size}px`;
      node.style.height = `${sheet.frame_h * size}px`;
      node.style.backgroundSize = `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`;
      node.style.backgroundPosition = `${-index * sheet.frame_w * size}px ${-clip.row * sheet.frame_h * size}px`;
      node.style.imageRendering = size < 1 ? "auto" : "pixelated";
      node.style.zIndex = String(Math.round(y));
      const label = tag.current;
      if (!label) return;
      label.style.left = `${rect.left + x * scale}px`;
      label.style.top = `${rect.top + y * scale - (sheet.anchor_y - (clip.box?.[1] ?? 0)) * size}px`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, place, sitting, walker, grid, rect, scale, spriteScale]);

  if (!sheet) return null;
  return (
    <>
      <div ref={element} className="map-hero" role="img" aria-label={member.name}
           style={{ backgroundImage: `url(${assetUrl(sheet.src)})` }} />
      <span ref={tag} className="map-hero-name" aria-hidden>{member.name}</span>
    </>
  );
}

export function MapParty({ leader, ...shared }: Props) {
  const [members, setMembers] = useState<Character[]>([]);
  const ids = leader.party.join(",");
  const trail = useRef<Point[]>([]);
  const { walker, grid } = shared;

  useEffect(() => {
    let active = true;
    // a companion that was deleted or cannot be loaded just does not show up
    Promise.all((ids ? ids.split(",") : []).map((id) => characters.get(Number(id)).catch(() => null)))
      .then((found) => active && setMembers(found.filter((member): member is Character => !!member)));
    return () => { active = false; };
  }, [ids]);

  // one place for each companion, the same function on every render so their drawing loops are not restarted
  const places = useRef<(() => Point)[]>([]);
  places.current = members.map((_, index) => places.current[index] ?? (() => {
    const now = walker.pose();
    const here: Point = { tile: [now.col, now.row], facing: now.facing || "se", straight: now.straight };
    const last = trail.current[0];
    // the first look, or the leader was put somewhere else at once (a bed)
    if (!last || stepLength(last.tile, here.tile) > 2) {
      trail.current = lineUp(walker.free, [Math.round(now.col), Math.round(now.row)], Math.ceil(members.length * SPACING) + 1);
    } else if (stepLength(last.tile, here.tile) > 0.05) {
      trail.current.unshift(here);
      if (trail.current.length > 600) trail.current.length = 600; // far more than the line is long
    }
    return behind(trail.current, (index + 1) * SPACING);
  }));
  useEffect(() => { trail.current = []; }, [grid, members]);

  return <>{members.map((member, index) => (
    <Follower key={member.id} member={member} place={places.current[index]} sitting={leader.sitting} {...shared} />
  ))}</>;
}
