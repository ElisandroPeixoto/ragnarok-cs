/** Skill effects: assets/effects/skills/<skill>/, see the README there. An effect is an optional sound (<id>.wav) and
 *  an optional picture (<id>.json + its sheet). The id says where and when it plays: <skill>_cast on the caster as the
 *  skill is used, <skill>_hit on the target when the blow lands, plain <skill> on the unit that receives it.
 *  A missing file just shows nothing. */
import { isAudioOn } from "./audioSettings";
import { assetUrl } from "./format";

export interface SkillEffect {
  src: string;
  frame_w: number;
  frame_h: number;
  cols: number;
  anchor_x: number; // the point of the frame that sits on the unit's feet
  anchor_y: number;
  clips: { play: { row: number; frames: number; fps: number } };
  /** for a still picture: how long it shows and how its size and opacity change */
  tween?: { duration: number; scale: [number, number]; alpha: [number, number] };
  image: HTMLImageElement;
}

export const skillId = (name: string) => name.toLowerCase().replace(/[\s-]+/g, "_");

const PHASES = ["", "_cast", "_hit"];
const effects = new Map<string, SkillEffect | null>();
const sounds = new Map<string, HTMLAudioElement>();
const lastPlayed = new Map<string, number>();
const folderOf = (id: string) => id.replace(/_(cast|hit)$/, "");
const soundOf = (id: string) => {
  let audio = sounds.get(id);
  if (!audio) {
    audio = new Audio(assetUrl(`effects/skills/${folderOf(id)}/${id}.wav`));
    audio.preload = "auto";
    sounds.set(id, audio);
  }
  return audio;
};

/** Loads what the skills need before they are first used. */
export function preloadSkillEffects(names: string[]): void {
  for (const id of names.flatMap((name) => PHASES.map((phase) => skillId(name) + phase))) {
    soundOf(id);
    if (effects.has(id)) continue;
    effects.set(id, null);
    fetch(assetUrl(`effects/skills/${folderOf(id)}/${id}.json`)!)
      .then((response) => (response.ok ? response.json() : null))
      .then((data: Omit<SkillEffect, "image"> | null) => {
        if (!data) return;
        const image = new Image();
        image.src = assetUrl(data.src)!;
        effects.set(id, { ...data, image });
      })
      .catch(() => {});
  }
}

export const skillEffect = (id: string) => effects.get(id) ?? null;

export function playSkillSound(id: string, delayMs = 0): void {
  if (!isAudioOn("sounds")) return;
  const now = performance.now();
  // an area skill sends one hit per enemy at once: one sound is enough
  if (now - (lastPlayed.get(id) ?? -1000) < 150) return;
  lastPlayed.set(id, now);
  const source = soundOf(id);
  window.setTimeout(() => {
    if (isAudioOn("sounds")) (source.cloneNode() as HTMLAudioElement).play().catch(() => {});
  }, delayMs);
}

export const effectSeconds = (effect: SkillEffect) =>
  effect.tween?.duration ?? effect.clips.play.frames / effect.clips.play.fps;

/** Draws the effect with the unit's feet at (x, y); `elapsed` is the time since the cast, in seconds. */
export function drawSkillEffect(context: CanvasRenderingContext2D, effect: SkillEffect, x: number, y: number, elapsed: number): void {
  if (elapsed < 0 || elapsed >= effectSeconds(effect) || !effect.image.complete || !effect.image.naturalWidth) return;
  const { frame_w: width, frame_h: height, tween } = effect;
  const clip = effect.clips.play;
  const frame = Math.min(clip.frames - 1, Math.floor(elapsed * clip.fps));
  const progress = tween ? elapsed / tween.duration : 0;
  const mix = ([from, to]: [number, number]) => from + (to - from) * progress;
  const scale = tween ? mix(tween.scale) : 1;
  const centerX = x - effect.anchor_x + width / 2;
  const centerY = y - effect.anchor_y + height / 2;
  context.globalAlpha = tween ? mix(tween.alpha) : 1;
  context.drawImage(effect.image, (frame % effect.cols) * width, (clip.row + Math.floor(frame / effect.cols)) * height, width, height,
    Math.round(centerX - (width * scale) / 2), Math.round(centerY - (height * scale) / 2), width * scale, height * scale);
  context.globalAlpha = 1;
}
