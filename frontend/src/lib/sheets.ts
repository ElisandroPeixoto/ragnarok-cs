import { useEffect, useState } from "react";
import { sprites } from "../api/endpoints";
import type { SheetData } from "../types";
import { composeCharacter } from "./characterSheet";

// Sprite sheet descriptions (frame size, anchor, clips) come from the backend; each one is fetched once.
// A name like "novice_male+1_male" is a character: body, head and maybe headgear, put together here (lib/characterSheet.ts).
const cache = new Map<string, SheetData>();
const pending = new Map<string, Promise<SheetData | null>>();

export function rememberSheets(sheets: Record<string, SheetData>): void {
  for (const [name, sheet] of Object.entries(sheets)) cache.set(name, sheet);
}

export function loadSheet(name: string): Promise<SheetData | null> {
  const known = cache.get(name);
  if (known) return Promise.resolve(known);
  let request = pending.get(name);
  if (!request) {
    const parts = name.split("+");
    request = (parts.length > 1
      ? Promise.all(parts.map(loadSheet)).then((sheets) => {
          if (sheets.some((sheet) => !sheet)) throw new Error(`Missing sheet for ${name}`);
          const [body, ...layers] = sheets as SheetData[];
          return composeCharacter(body, ...layers);
        })
      : sprites.get(encodeURIComponent(name)))
      .then((sheet) => {
        cache.set(name, sheet);
        return sheet;
      })
      .catch(() => null)
      .finally(() => pending.delete(name));
    pending.set(name, request);
  }
  return request;
}

export function useSheet(name: string | null | undefined): SheetData | null {
  const [sheet, setSheet] = useState<SheetData | null>(name ? cache.get(name) ?? null : null);
  useEffect(() => {
    let active = true;
    if (!name) {
      setSheet(null);
      return;
    }
    const known = cache.get(name);
    if (known) setSheet(known);
    else {
      setSheet(null);
      loadSheet(name).then((loaded) => active && setSheet(loaded));
    }
    return () => {
      active = false;
    };
  }, [name]);
  return sheet;
}

// ---------- images ----------
const images = new Map<string, HTMLImageElement>();

/** Loads an image once (the canvas draws from these). */
export function loadImage(src: string): HTMLImageElement {
  let image = images.get(src);
  if (!image) {
    image = new Image();
    image.decoding = "async";
    image.src = src;
    images.set(src, image);
  }
  return image;
}
