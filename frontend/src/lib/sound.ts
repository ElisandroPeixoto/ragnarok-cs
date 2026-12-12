/** Sound effects: assets/effects/sounds/<who>/<who>_<what>.wav
 *  (who = "hero" or a monster's sprite folder). A file that
 *  is not there just stays silent. The mute choice is kept in this browser. */
import { useState } from "react";
import { assetUrl } from "./format";

export type SoundAction = "attack" | "damage" | "die" | "move";

const KEY = "rcs_sound";
const loaded = new Map<string, HTMLAudioElement>();
let muted = localStorage.getItem(KEY) === "off";

export function playSound(who: string, action: SoundAction, delayMs = 0): void {
  if (muted) return;
  const name = `${who}_${action}`;
  let audio = loaded.get(name);
  if (!audio) {
    audio = new Audio(assetUrl(`effects/sounds/${who}/${name}.wav`));
    audio.preload = "auto";
    loaded.set(name, audio);
  }
  const source = audio;
  const start = () => {
    if (muted) return;   // muted while this one was waiting its turn
    // a copy for each play, so two hits at once do not cut each other; a missing file or a blocked play is ignored
    (source.cloneNode() as HTMLAudioElement).play().catch(() => {});
  };
  if (delayMs > 0) window.setTimeout(start, delayMs);
  else start();
}

export function useSoundSwitch(): [boolean, () => void] {
  const [on, setOn] = useState(!muted);
  const toggle = () => {
    muted = on;
    localStorage.setItem(KEY, muted ? "off" : "on");
    setOn(!on);
  };
  return [on, toggle];
}
