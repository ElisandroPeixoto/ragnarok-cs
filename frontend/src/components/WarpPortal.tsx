import { useEffect, useRef, useState } from "react";
import { assetUrl } from "../lib/format";
import type { SheetData } from "../types";

// The warp portal drawn on each way to another map (assets/effects/warp_portal/).

/** Size on the map's stage */
const PORTAL_SCALE = 0.55;
/** The part that takes clicks, in frame pixels around the anchor: the ring, not the glow around it */
const HIT = { width: 130, height: 90 };

let loading: Promise<SheetData> | null = null;
const loadPortal = () => (loading ??= fetch(assetUrl("effects/warp_portal/warp_portal.json")!).then((reply) => reply.json()));

/** `x`/`y`: the portal's center on the ground, in screen pixels of the map's frame; `scale`: screen per stage pixel */
export function WarpPortal({ name, x, y, scale, onClick }: {
  name: string; x: number; y: number; scale: number; onClick: () => void;
}) {
  const [sheet, setSheet] = useState<SheetData | null>(null);
  const picture = useRef<HTMLSpanElement>(null);
  const size = PORTAL_SCALE * scale;

  useEffect(() => {
    let active = true;
    loadPortal().then((loaded) => active && setSheet(loaded)).catch(() => { loading = null; });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!sheet) return;
    const clip = sheet.clips.idle;
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      const index = Math.floor((performance.now() / 1000) * clip.fps) % clip.frames;
      if (picture.current) picture.current.style.backgroundPosition = `${-index * sheet.frame_w * size}px 0`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [sheet, size]);

  if (!sheet) return null;
  const [width, height] = [HIT.width * size, HIT.height * size];
  return (
    <button type="button" className="map-portal" title={`Go to ${name}`} aria-label={`Go to ${name}`}
            style={{ left: x - width / 2, top: y - height / 2, width, height }}
            onClick={(event) => { event.stopPropagation(); onClick(); }}>
      <span ref={picture} style={{
        left: width / 2 - sheet.anchor_x * size, top: height / 2 - sheet.anchor_y * size,
        width: sheet.frame_w * size, height: sheet.frame_h * size,
        backgroundImage: `url(${assetUrl(sheet.src)})`,
        backgroundSize: `${sheet.frame_w * sheet.cols * size}px ${sheet.frame_h * sheet.rows * size}px`,
      }} />
    </button>
  );
}
