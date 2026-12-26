/** The zoom a map opens with (and goes back to on reset), chosen in Settings and kept in this browser. */
import { useSyncExternalStore } from "react";
import { DEFAULT_ZOOM } from "./zoom";

export const ZOOM_CHOICES = [1, 1.5, 2, 2.5, 3];

const KEY = "rcs_zoom";
const listeners = new Set<() => void>();
const stored = Number(localStorage.getItem(KEY));
let zoom = ZOOM_CHOICES.includes(stored) ? stored : DEFAULT_ZOOM;

export const mapZoom = () => zoom;

export function setMapZoom(value: number): void {
  zoom = value;
  localStorage.setItem(KEY, String(value));
  listeners.forEach((listener) => listener());
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
};

export const useMapZoom = () => useSyncExternalStore(subscribe, mapZoom);
