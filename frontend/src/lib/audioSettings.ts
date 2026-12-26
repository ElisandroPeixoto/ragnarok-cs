/** Whether sound effects and music are on, and how loud. One store for every screen, kept in this browser. */
import { useSyncExternalStore } from "react";

export type AudioChannel = "sounds" | "music";

const KEYS: Record<AudioChannel, string> = { sounds: "rcs_sound", music: "rcs_music" };
const VOLUME_KEYS: Record<AudioChannel, string> = { sounds: "rcs_sound_volume", music: "rcs_music_volume" };
const listeners = new Set<() => void>();
const storedVolume = (channel: AudioChannel) => {
  const value = Number(localStorage.getItem(VOLUME_KEYS[channel]) ?? 1);
  return value >= 0 && value <= 1 ? value : 1;
};
/** 0-1 of each channel's full volume */
const volume: Record<AudioChannel, number> = { sounds: storedVolume("sounds"), music: storedVolume("music") };
const on: Record<AudioChannel, boolean> = {
  sounds: localStorage.getItem(KEYS.sounds) !== "off",
  music: localStorage.getItem(KEYS.music) !== "off",
};

export const isAudioOn = (channel: AudioChannel) => on[channel];

export const audioVolume = (channel: AudioChannel) => volume[channel];

export function setAudioVolume(channel: AudioChannel, value: number): void {
  volume[channel] = value;
  localStorage.setItem(VOLUME_KEYS[channel], String(value));
  listeners.forEach((listener) => listener());
}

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

export function useAudioVolume(channel: AudioChannel): [number, (value: number) => void] {
  return [useSyncExternalStore(subscribe, () => volume[channel]), (value) => setAudioVolume(channel, value)];
}
