/** Whether sound effects and music are on. One store for every screen, kept in this browser. */
import { useSyncExternalStore } from "react";

export type AudioChannel = "sounds" | "music";

const KEYS: Record<AudioChannel, string> = { sounds: "rcs_sound", music: "rcs_music" };
const listeners = new Set<() => void>();
const on: Record<AudioChannel, boolean> = {
  sounds: localStorage.getItem(KEYS.sounds) !== "off",
  music: localStorage.getItem(KEYS.music) !== "off",
};

export const isAudioOn = (channel: AudioChannel) => on[channel];

export function toggleAudio(channel: AudioChannel): void {
  on[channel] = !on[channel];
  localStorage.setItem(KEYS[channel], on[channel] ? "on" : "off");
  listeners.forEach((listener) => listener());
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
};

export function useAudioOn(channel: AudioChannel): [boolean, () => void] {
  return [useSyncExternalStore(subscribe, () => on[channel]), () => toggleAudio(channel)];
}
