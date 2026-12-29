import { useEffect, useRef } from "react";
import type { Tile } from "../lib/tileWalk";

/** The step on the map's tiles that goes each way on the screen (the grid is isometric) */
const STEPS: Record<string, Tile> = { ArrowUp: [-1, -1], ArrowDown: [1, 1], ArrowLeft: [-1, 1], ArrowRight: [1, -1] };

/** Walks while an arrow key is held, one step after the other; two keys together go diagonally. `step` walks toward
 *  `[dcol, drow]` and resolves false when the walk cannot go on. */
export function useArrowKeys(step: (way: Tile) => Promise<boolean>) {
  const latest = useRef(step);
  latest.current = step;

  useEffect(() => {
    const held = new Set<string>();
    let walking = false;
    let mounted = true;

    /** Where the held keys point, as a single tile step */
    const way = (): Tile | null => {
      const [col, row] = [...held].reduce(([c, r], key) => [c + STEPS[key][0], r + STEPS[key][1]], [0, 0]);
      return col || row ? [Math.sign(col), Math.sign(row)] : null;
    };
    const run = async () => {
      if (walking) return;
      walking = true;
      // a moment for the second key of a diagonal to go down
      await new Promise((resolve) => setTimeout(resolve, 40));
      let next = way();
      while (mounted && next && (await latest.current(next))) next = way();
      walking = false;
    };

    const down = (event: KeyboardEvent) => {
      if (!(event.key in STEPS) || event.ctrlKey || event.altKey || event.metaKey) return;
      // typing in a field or a pop up being open: the keys are theirs
      if ((event.target as Element).closest?.("input, select, textarea") || document.querySelector(".overlay")) return;
      event.preventDefault(); // the page does not scroll
      held.add(event.key);
      run();
    };
    const up = (event: KeyboardEvent) => held.delete(event.key);
    const clear = () => held.clear();
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    window.addEventListener("blur", clear);
    return () => {
      mounted = false;
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      window.removeEventListener("blur", clear);
    };
  }, []);
}
