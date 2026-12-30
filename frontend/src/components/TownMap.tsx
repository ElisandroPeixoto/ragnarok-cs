import { useCallback, useEffect, useRef, useState } from "react";
import { Eye, EyeOff, LocateFixed, Maximize, Minus, Plus } from "lucide-react";
import type { Place } from "../types";
import { assetUrl } from "../lib/format";
import { placeIcon } from "../lib/places";
import { mapZoom, useMapZoom } from "../lib/mapZoom";
import * as zoomLib from "../lib/zoom";
import type { MapRect } from "./MapWalkLayer";

const PLACES_VISIBLE_MS = 5000;
const CAMERA_EASE = 0.12; // share of the remaining distance the camera covers each frame
const FOLLOW_KEY = "rcs_map_follow";

/** What the view centers on (on opening, on reset and, if the player turns it on, while walking): a point of the image,
 *  as fractions (0-1) */
export interface ViewCenter { at: () => [number, number]; moving: boolean }

/** The town map with clickable place markers; zooms with the wheel, the +/- buttons or a pinch, and drags. */
export function TownMap({ image, places, isSelected, onPlace, onTap, focus, recenter, corner, below, detail = 1, sea, children }: {
  image: string | null; places: Place[]; isSelected: (place: Place) => boolean; onPlace: (place: Place) => void;
  /** a click or tap on the map itself, as fractions (0-1) of the image */
  onTap?: (x: number, y: number, touch: boolean) => void;
  focus?: ViewCenter;
  /** how many times larger than usual the map is (see lib/zoom.ts) */
  detail?: number;
  /** a control of its own in the lower right corner */
  corner?: React.ReactNode;
  /** controls listed under the zoom buttons */
  below?: React.ReactNode;
  /** an animated picture repeated under the image (whose sea is see-through), every `tile` of the image's width */
  sea?: { image: string; tile: number };
  /** changing it centers the view on `focus` once */
  recenter?: number;
  /** drawn over the image, following its zoom */
  children?: (rect: MapRect) => React.ReactNode;
}) {
  const frame = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  /** The default zoom, centered on the character */
  const homeView = (): zoomLib.View => {
    const [x, y] = focus?.at() ?? [0.5, 0.5];
    return zoomLib.clampView(mapZoom() * detail, x, y, sizeRef.current.width, sizeRef.current.height, detail);
  };
  const sizeRef = useRef(size);
  sizeRef.current = size;
  const [view, setView] = useState<zoomLib.View>(homeView);
  // off unless the player turns it on; the choice is remembered. The camera then keeps the character in the middle
  // while they walk, until the map is dragged away
  const [follow, setFollow] = useState(() => localStorage.getItem(FOLLOW_KEY) === "on");
  const chasing = useRef(false);
  const focusRef = useRef(focus);
  focusRef.current = focus;

  useEffect(() => {
    if (follow && focus?.moving) chasing.current = true;
  }, [follow, focus?.moving]);

  // the character was moved without walking (woke up in a bed): bring the view to it, follow on or off
  useEffect(() => {
    if (recenter) chasing.current = true;
  }, [recenter]);

  const toggleFollow = () => {
    localStorage.setItem(FOLLOW_KEY, follow ? "off" : "on");
    chasing.current = !follow; // turning it on brings the view to the character at once
    setFollow(!follow);
  };

  useEffect(() => {
    let frame = 0;
    const step = () => {
      frame = requestAnimationFrame(step);
      const target = focusRef.current;
      if (!target || !chasing.current) return;
      const [x, y] = target.at();
      setView((current) => {
        const [zoom, cx, cy] = current;
        const { width, height } = sizeRef.current;
        const [, tx, ty] = zoomLib.clampView(zoom, x, y, width, height, detail);
        if (Math.abs(tx - cx) + Math.abs(ty - cy) < 0.0005) {
          if (!target.moving) chasing.current = false;
          return current;
        }
        return zoomLib.clampView(zoom, cx + (tx - cx) * CAMERA_EASE, cy + (ty - cy) * CAMERA_EASE, width, height, detail);
      });
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [detail]);

  // a new default zoom in Settings shows at once on the map behind the pop up
  const preferred = useMapZoom();
  const applied = useRef(preferred);
  useEffect(() => {
    if (applied.current === preferred) return;
    applied.current = preferred;
    setView(homeView());
  }, [preferred]); // eslint-disable-line react-hooks/exhaustive-deps

  // the labels start hidden and, once asked for, hide again on their own
  const [showPlaces, setShowPlaces] = useState(false);

  useEffect(() => {
    const element = frame.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setSize({ width: element.clientWidth, height: element.clientHeight }));
    observer.observe(element);
    sizeRef.current = { width: element.clientWidth, height: element.clientHeight };
    setSize(sizeRef.current);
    setView(homeView());
    return () => observer.disconnect();
  }, [image]);

  useEffect(() => {
    if (!showPlaces) return;
    const timer = window.setTimeout(() => setShowPlaces(false), PLACES_VISIBLE_MS);
    return () => window.clearTimeout(timer);
  }, [showPlaces]);

  const zoomBy = useCallback((factor: number, x: number, y: number) =>
    setView((current) => zoomLib.zoomAt(current, factor, x, y, sizeRef.current.width, sizeRef.current.height, detail)),
    [detail]);

  // the wheel needs a non-passive listener to keep the page from scrolling
  useEffect(() => {
    const element = frame.current;
    if (!element) return;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const rect = element.getBoundingClientRect();
      zoomBy(event.deltaY < 0 ? zoomLib.WHEEL_STEP : 1 / zoomLib.WHEEL_STEP, event.clientX - rect.left, event.clientY - rect.top);
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    return () => element.removeEventListener("wheel", onWheel);
  }, [image, zoomBy]);

  // pointer gestures: one pointer drags, two pinch
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const moved = useRef(false);
  const pinch = useRef(0);
  const touch = useRef(false);

  /** The image point under the pointer, as fractions (0-1) */
  function toImage(event: { clientX: number; clientY: number }): [number, number] {
    const bounds = frame.current!.getBoundingClientRect();
    const [left, top, width, height] = zoomLib.imageRect(view, bounds.width, bounds.height);
    return [(event.clientX - bounds.left - left) / width, (event.clientY - bounds.top - top) / height];
  }
  const onClick = (event: React.MouseEvent) => {
    if (moved.current || (event.target as HTMLElement).closest("button, .town-controls, .map-actions, .map-head")) return;
    if (follow) chasing.current = true; // a new order brings a dragged camera back
    onTap?.(...toImage(event), touch.current);
  };

  const onPointerDown = (event: React.PointerEvent) => {
    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
    moved.current = false;
    pinch.current = 0;
    touch.current = event.pointerType === "touch";
  };
  const onPointerMove = (event: React.PointerEvent) => {
    const known = pointers.current.get(event.pointerId);
    if (!known) return; // no button down: the mouse is only passing over
    const { width, height } = sizeRef.current;
    if (pointers.current.size === 1) {
      const dx = event.clientX - known.x;
      const dy = event.clientY - known.y;
      if (Math.abs(dx) + Math.abs(dy) > 0) {
        if (!moved.current && Math.abs(dx) + Math.abs(dy) < 3) return;
        if (!moved.current) (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
        moved.current = true;
        chasing.current = false;
        pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
        setView((current) => zoomLib.pan(current, dx, dy, width, height, detail));
      }
    } else if (pointers.current.size === 2) {
      pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
      const [a, b] = [...pointers.current.values()];
      const distance = Math.hypot(a.x - b.x, a.y - b.y);
      if (pinch.current) {
        const rect = frame.current!.getBoundingClientRect();
        zoomBy(distance / pinch.current, (a.x + b.x) / 2 - rect.left, (a.y + b.y) / 2 - rect.top);
      }
      pinch.current = distance;
      moved.current = true;
    }
  };
  const onPointerUp = (event: React.PointerEvent) => {
    pointers.current.delete(event.pointerId);
    pinch.current = 0;
  };

  if (!image) return <div className="town-frame empty">{below && <div className="town-controls">{below}</div>}{corner}</div>;

  const { width, height } = size;
  const [left, top, imageWidth, imageHeight] = zoomLib.imageRect(view, width, height);
  const center: [number, number] = [width / 2, height / 2];

  return (
    <div className="town-frame" ref={frame} onPointerDown={onPointerDown} onPointerMove={onPointerMove}
         onPointerUp={onPointerUp} onPointerCancel={onPointerUp} onClick={onClick}>
      {sea && <div className="town-sea" style={{ left, top, width: imageWidth, height: imageHeight,
        backgroundImage: `url(${assetUrl(sea.image)})`, backgroundSize: `${imageWidth * sea.tile}px` }} />}
      <img className="town-image" src={assetUrl(image)} alt="" draggable={false}
           style={{ left, top, width: imageWidth, height: imageHeight }} />
      {children?.({ left, top, width: imageWidth, height: imageHeight, frameWidth: width, frameHeight: height })}
      {showPlaces && places.map((place) => {
        const [x, y] = [left + place.x * imageWidth, top + place.y * imageHeight];
        if (x < -20 || y < -20 || x > width + 20 || y > height + 20) return null; // zoomed out of sight
        const Icon = placeIcon(place.icon);
        const selected = isSelected(place);
        return (
          <button key={place.id} className={`marker ${selected ? "selected" : ""}`} title={place.name}
                  style={{ left: x, top: y }}
                  onClick={() => !moved.current && onPlace(place)}>
            <Icon size={13} aria-hidden /><span>{place.name}</span>
          </button>
        );
      })}
      {corner}
      <div className="town-controls" onPointerDown={(e) => e.stopPropagation()}>
        <button className="pill" onClick={() => setShowPlaces(!showPlaces)}>
          {showPlaces ? <EyeOff size={16} /> : <Eye size={16} />}{showPlaces ? "Hide Places" : "View Places"}
        </button>
        <div className="zoom-buttons">
          <button className="round" title="Zoom out" onClick={() => zoomBy(1 / zoomLib.BUTTON_STEP, ...center)}><Minus size={18} /></button>
          <button className="round" title="Zoom in" onClick={() => zoomBy(zoomLib.BUTTON_STEP, ...center)}><Plus size={18} /></button>
          <button className="round" title="Reset zoom" onClick={() => setView(homeView())}><Maximize size={16} /></button>
          {focus && <button className={`round ${follow ? "on" : ""}`} aria-pressed={follow} onClick={toggleFollow}
            title="Keep the character centered while walking" aria-label="Keep the character centered while walking"><LocateFixed size={16} /></button>}
        </div>
        {below}
      </div>
    </div>
  );
}
