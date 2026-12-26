import { useEffect, useRef } from "react";
import { assetUrl } from "../lib/format";
import { tileToPixel } from "../pages/battle/model";
import type { MapGrid } from "../types";
import type { Walker } from "./useWalker";

/** The map in small, in a corner of the screen, with a dot where the character is. */
export function MiniMap({ grid, walker }: { grid: MapGrid; walker: Walker }) {
  const dot = useRef<HTMLSpanElement>(null);
  const { image, x, y, width, height, size } = grid.minimap!;

  // moved by hand, so walking does not re-render the page
  useEffect(() => {
    let frame = 0;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      if (!dot.current) return;
      const here = walker.pose();
      const [px, py] = tileToPixel(here.col, here.row, grid);
      dot.current.style.left = `${((px - x) / width) * 100}%`;
      dot.current.style.top = `${((py - y) / height) * 100}%`;
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [grid, walker.pose, x, y, width, height]);

  // taps on it are not orders to walk
  const keep = (event: React.SyntheticEvent) => event.stopPropagation();
  return (
    <div className="minimap" onPointerDown={keep} onClick={keep}>
      <img src={assetUrl(image)} width={size[0]} height={size[1]} alt="Minimap" draggable={false} />
      <span ref={dot} className="minimap-dot" />
    </div>
  );
}
