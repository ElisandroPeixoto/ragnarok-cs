// Zoom and pan of the town map (pure functions, no UI).
// The view is [zoom, cx, cy]: `zoom` goes from MIN_ZOOM (the whole image) to MAX_ZOOM, and (cx, cy) is the point of the
// image, as fractions (0-1), shown at the center of the viewport. The image is always kept covering the viewport.
export const MIN_ZOOM = 1;
export const MAX_ZOOM = 3;
export const DEFAULT_ZOOM = 2; // how a map opens, and what reset goes back to
export const BUTTON_STEP = 1.4; // factor of each "+" / "-" click
export const WHEEL_STEP = 1.15; // factor of each mouse wheel notch

export type View = readonly [number, number, number];
export const DEFAULT_VIEW: View = [DEFAULT_ZOOM, 0.5, 0.5];

// `detail` is how many times larger than the usual 1200px stage a map is: its zoom levels grow with it, so the
// characters open at the same size on every map.
export function clampView(zoom: number, cx: number, cy: number, detail = 1): View {
  const z = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM * detail, zoom));
  const half = 0.5 / z;
  return [z, Math.max(half, Math.min(1 - half, cx)), Math.max(half, Math.min(1 - half, cy))];
}

/** left, top, width, height of the zoomed image inside a viewport of vw x vh */
export function imageRect(view: View, vw: number, vh: number): [number, number, number, number] {
  const [zoom, cx, cy] = view;
  const width = vw * zoom;
  const height = vh * zoom;
  return [vw / 2 - cx * width, vh / 2 - cy * height, width, height];
}

export function zoomAt(view: View, factor: number, px: number, py: number, vw: number, vh: number,
                       detail = 1): View {
  const zoom = view[0];
  const newZoom = Math.max(MIN_ZOOM, Math.min(MAX_ZOOM * detail, zoom * factor));
  if (newZoom === zoom) return view;
  const [left, top, width, height] = imageRect(view, vw, vh);
  const u = (px - left) / width; // the image point under the cursor
  const v = (py - top) / height;
  const newWidth = vw * newZoom;
  const newHeight = vh * newZoom;
  const newLeft = px - u * newWidth;
  const newTop = py - v * newHeight;
  return clampView(newZoom, (vw / 2 - newLeft) / newWidth, (vh / 2 - newTop) / newHeight, detail);
}

export function pan(view: View, dx: number, dy: number, vw: number, vh: number, detail = 1): View {
  const [zoom, cx, cy] = view;
  return clampView(zoom, cx - dx / (vw * zoom), cy - dy / (vh * zoom), detail);
}
