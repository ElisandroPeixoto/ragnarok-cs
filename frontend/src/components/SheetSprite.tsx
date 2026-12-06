import { useEffect, useRef } from "react";
import { assetUrl } from "../lib/format";
import { useSheet } from "../lib/sheets";

interface Props {
  sheet: string;
  clip: string;
  height: number;
  /** with a width too, the sprite is fitted inside width x height and centered */
  width?: number;
  className?: string;
}

/** Loops one clip of a sprite sheet, cropped to the clip's box. The frames are stepped by the browser (Web Animations),
 *  so a card costs no JavaScript per frame. */
export function SheetSprite({ sheet: name, clip: clipName, height, width, className }: Props) {
  const sheet = useSheet(name);
  const inner = useRef<HTMLDivElement>(null);
  const clip = sheet?.clips[clipName] ?? (sheet ? Object.values(sheet.clips)[0] : undefined);

  const box = sheet && clip ? (clip.box ?? [0, 0, sheet.frame_w, sheet.frame_h]) : [1, 1, 1, 1];
  const scale = width === undefined ? height / box[3] : Math.min(width / box[2], height / box[3]);

  useEffect(() => {
    const element = inner.current;
    if (!element || !sheet || !clip || typeof element.animate !== "function") return;
    const start = -box[0] * scale;
    const end = -(clip.frames * sheet.frame_w + box[0]) * scale;
    const animation = element.animate(
      [{ backgroundPositionX: `${start}px` }, { backgroundPositionX: `${end}px` }],
      { duration: (clip.frames / clip.fps) * 1000, iterations: Infinity, easing: `steps(${clip.frames}, end)` },
    );
    return () => animation.cancel();
  }, [sheet, clip, box[0], scale]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!sheet || !clip) {
    return <div className={className} style={{ width: width ?? height * 0.6, height }} />;
  }
  const frameW = box[2] * scale;
  const frameH = box[3] * scale;
  return (
    <div className={`sheet-sprite ${className ?? ""}`}
         style={{ width: width ?? frameW, height, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div ref={inner} style={{
        width: frameW, height: frameH, imageRendering: "pixelated",
        backgroundImage: `url(${assetUrl(sheet.src)})`,
        backgroundSize: `${sheet.frame_w * sheet.cols * scale}px ${sheet.frame_h * sheet.rows * scale}px`,
        backgroundPosition: `${-box[0] * scale}px ${-(clip.row * sheet.frame_h + box[1]) * scale}px`,
      }} />
    </div>
  );
}

/** Clip used as a monster's picture outside the battle board (map cards, battle unit cards) */
export const MONSTER_PICTURE_CLIP = "idle_sw";
/** Out-of-combat Idle pose: standing, facing front */
export const STAND_CLIP = "stand_s";
export const WALK_CLIP = "walk_se";

export function MonsterSprite({ sheet, width, height }: { sheet: string; width: number; height: number }) {
  return <SheetSprite sheet={sheet} clip={MONSTER_PICTURE_CLIP} width={width} height={height} />;
}

/** The character standing and facing front (selection, creation, profile, inventory). */
export function JobSprite({ sheet, height, clip = STAND_CLIP }: { sheet: string | null; height: number; clip?: string }) {
  if (!sheet) return <div style={{ height, width: height * 0.5 }} />;
  return <SheetSprite sheet={sheet} clip={clip} height={height} />;
}
