/** Skill effects: assets/effects/skills/<skill>/, see the README there. An effect is an optional sound (<id>.wav) and
 *  an optional picture (<id>.json + its sheet). The id says where and when it plays: <skill>_cast on the caster as the
 *  skill is used, <skill>_hit on the target when the blow lands, plain <skill> on the unit that receives it.
 *  A missing file just shows nothing, and is not asked for. */
import { audioVolume, isAudioOn } from "./audioSettings";
import { hasEffectFile } from "./effectFiles";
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
  /** seconds from the cast to the blow: the damage number, the hit effect and its sound wait for it */
  impact?: number;
  /** for "_fly": which frame flies, and how far from its left edge the head is */
  fly_frame?: number;
  head_x?: number;
  image: HTMLImageElement;
}

export const skillId = (name: string) => name.toLowerCase().replace(/[\s-]+/g, "_");

const PHASES = ["", "_cast", "_hit", "_fly", "_path", "_loop"];
const effects = new Map<string, SkillEffect | null>();
const sounds = new Map<string, HTMLAudioElement>();
const lastPlayed = new Map<string, number>();
const folderOf = (id: string) => id.replace(/_(cast|hit|fly|path|loop)$/, "");
const soundOf = (id: string) => {
  const path = `effects/skills/${folderOf(id)}/${id}.wav`;
  if (!hasEffectFile(path)) return null;
  let audio = sounds.get(id);
  if (!audio) {
    audio = new Audio(assetUrl(path));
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
    const path = `effects/skills/${folderOf(id)}/${id}.json`;
    if (!hasEffectFile(path)) continue;
    fetch(assetUrl(path)!)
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
  if (!source) return;
  window.setTimeout(() => {
    if (!isAudioOn("sounds")) return;
    const copy = source.cloneNode() as HTMLAudioElement;
    copy.volume = audioVolume("sounds");
    copy.play().catch(() => {});
  }, delayMs);
}

export const effectSeconds = (effect: SkillEffect) =>
  effect.tween?.duration ?? effect.clips.play.frames / effect.clips.play.fps;

/** One frame of the sheet with the picture's anchor at (x, y) */
function drawFrame(context: CanvasRenderingContext2D, effect: SkillEffect, frame: number, x: number, y: number): void {
  const { frame_w: width, frame_h: height } = effect;
  context.drawImage(effect.image, (frame % effect.cols) * width, (effect.clips.play.row + Math.floor(frame / effect.cols)) * height,
    width, height, x - effect.anchor_x, y - effect.anchor_y, width, height);
}

const ready = (effect: SkillEffect) => effect.image.complete && effect.image.naturalWidth > 0;

/** An effect that stays (Fire Wall, Safety Wall): `time` in seconds drives its loop. */
export function drawLoop(context: CanvasRenderingContext2D, effect: SkillEffect, x: number, y: number, time: number, alpha = 1): void {
  if (!ready(effect)) return;
  context.globalAlpha = alpha;
  drawFrame(context, effect, Math.floor(time * effect.clips.play.fps) % effect.clips.play.frames, Math.round(x), Math.round(y));
  context.globalAlpha = 1;
}

/** A still frame of an effect, e.g. the ice around a frozen monster. */
export function drawStill(context: CanvasRenderingContext2D, effect: SkillEffect, x: number, y: number, frame: number, alpha: number): void {
  if (!ready(effect)) return;
  context.globalAlpha = alpha;
  drawFrame(context, effect, frame, Math.round(x), Math.round(y));
  context.globalAlpha = 1;
}

/** Something going from the caster's (fx, fy) to the target's (tx, ty), both at the feet, arriving after `impact`:
 *  "_fly" is one picture turned towards the target; "_path" is a trail that rises along the ground. */
export function drawTravel(context: CanvasRenderingContext2D, effect: SkillEffect, id: string, fx: number, fy: number,
                           tx: number, ty: number, elapsed: number): void {
  const seconds = effect.impact ?? 0.5;
  if (elapsed < 0 || !ready(effect)) return;
  if (id.endsWith("_fly")) {
    if (elapsed >= seconds) return;
    const progress = elapsed / seconds;
    context.save();
    context.translate(fx + (tx - fx) * progress, fy + (ty - fy) * progress - 34);
    context.rotate(Math.atan2(ty - fy, tx - fx));
    // by default Fire Ball's: the frame with the longest tail, its head at about 230 of the 244 px
    context.drawImage(effect.image, (effect.fly_frame ?? 5) * effect.frame_w, 0, effect.frame_w, effect.frame_h,
      -(effect.head_x ?? 230), -effect.frame_h / 2, effect.frame_w, effect.frame_h);
    context.restore();
    return;
  }
  const STEPS = 4;
  for (let step = 1; step <= STEPS; step++) {
    const since = elapsed - (seconds * (step - 1)) / STEPS;
    const frame = Math.floor(since * effect.clips.play.fps);
    if (since < 0 || frame >= effect.clips.play.frames) continue;
    context.save();
    context.translate(fx + ((tx - fx) * step) / STEPS, fy + ((ty - fy) * step) / STEPS);
    context.scale(tx < fx ? -0.45 : 0.45, 0.45);
    // the sheet's spikes stand to the right of its anchor: bring their middle onto the point
    drawFrame(context, effect, frame, -65, 0);
    context.restore();
  }
}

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
