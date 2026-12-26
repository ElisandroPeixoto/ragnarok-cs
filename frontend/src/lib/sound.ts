/** Sound effects: assets/effects/sounds/<who>/<who>_<what>.wav
 *  (who = "hero" or a monster's sprite folder). A file that
 *  is not there just stays silent, and is not asked for. The mute choice is kept in this browser. */
import { audioVolume, isAudioOn, useAudioOn } from "./audioSettings";
import { hasEffectFile } from "./effectFiles";
import { assetUrl } from "./format";

export type SoundAction = "attack" | "damage" | "die" | "move";

const loaded = new Map<string, HTMLAudioElement>();

export function playSound(who: string, action: SoundAction, delayMs = 0): void {
  playFile(who, `${who}_${action}`, delayMs);
}

/** The hero's weapon: hero/_attack_<weapon>.wav when swinging it, hero/_hit_<weapon>.wav when the blow lands. */
export function playWeaponSound(weapon: string, moment: "attack" | "hit", delayMs = 0): void {
  playFile("hero", `_${moment}_${weapon}`, delayMs);
}

function playFile(folder: string, name: string, delayMs: number): void {
  const path = `effects/sounds/${folder}/${name}.wav`;
  if (!isAudioOn("sounds") || !hasEffectFile(path)) return;
  let audio = loaded.get(name);
  if (!audio) {
    audio = new Audio(assetUrl(path));
    audio.preload = "auto";
    loaded.set(name, audio);
  }
  const source = audio;
  const start = () => {
    if (!isAudioOn("sounds")) return;   // muted while this one was waiting its turn
    // a copy for each play, so two hits at once do not cut each other; a missing file or a blocked play is ignored
    const copy = source.cloneNode() as HTMLAudioElement;
    copy.volume = audioVolume("sounds");
    copy.play().catch(() => {});
  };
  if (delayMs > 0) window.setTimeout(start, delayMs);
  else start();
}

/** The speaker button over the battle board (the same switch as the Sounds setting). */
export const useSoundSwitch = () => useAudioOn("sounds");
