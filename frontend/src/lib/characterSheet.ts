import type { Clip, SheetData } from "../types";
import { assetUrl } from "./format";

// A character is two sheets, a body and a head, with the same clips and frames. They are drawn together ONCE into a
// new sheet kept in memory, so everything that animates it (cards and the battle board) costs the same as before.
// Both sheets are laid out around the feet (their anchors); `head_offset` is the body's per-frame correction.

function image(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const element = new Image();
    element.onload = () => resolve(element);
    element.onerror = () => reject(new Error(`Could not load ${src}`));
    element.src = src;
  });
}

export async function composeCharacter(body: SheetData, head: SheetData): Promise<SheetData> {
  const [bodyImage, headImage] = await Promise.all([image(assetUrl(body.src)!), image(assetUrl(head.src)!)]);

  const offsets = Object.values(body.clips).flatMap((clip) => clip.head_offset ?? []);
  const reach = (axis: 0 | 1) => Math.max(0, ...offsets.map((offset) => Math.abs(offset[axis])));
  const [extraX, extraY] = [reach(0), reach(1)];

  // the new frame holds both, feet (anchor) on the same point
  const anchorX = Math.max(body.anchor_x, head.anchor_x + extraX);
  const anchorY = Math.max(body.anchor_y, head.anchor_y + extraY);
  const frameW = anchorX + Math.max(body.frame_w - body.anchor_x, head.frame_w - head.anchor_x + extraX);
  const frameH = anchorY + Math.max(body.frame_h - body.anchor_y, head.frame_h - head.anchor_y + extraY);

  const canvas = document.createElement("canvas");
  canvas.width = frameW * body.cols;
  canvas.height = frameH * body.rows;
  const context = canvas.getContext("2d")!;
  context.imageSmoothingEnabled = false;

  const clips: Record<string, Clip> = {};
  for (const [name, clip] of Object.entries(body.clips)) {
    const headClip = head.clips[name];
    const boxes: number[][] = [];
    for (let frame = 0; frame < clip.frames; frame++) {
      const x = frame * frameW + anchorX;
      const y = clip.row * frameH + anchorY;
      context.drawImage(bodyImage, frame * body.frame_w, clip.row * body.frame_h, body.frame_w, body.frame_h,
        x - body.anchor_x, y - body.anchor_y, body.frame_w, body.frame_h);
      if (!headClip) continue;
      const [dx, dy] = clip.head_offset?.[frame] ?? [0, 0];
      context.drawImage(headImage, Math.min(frame, headClip.frames - 1) * head.frame_w, headClip.row * head.frame_h,
        head.frame_w, head.frame_h, x - head.anchor_x + dx, y - head.anchor_y + dy, head.frame_w, head.frame_h);
      if (headClip.box) {
        boxes.push([headClip.box[0] - head.anchor_x + dx + anchorX, headClip.box[1] - head.anchor_y + dy + anchorY,
          headClip.box[2], headClip.box[3]]);
      }
    }
    if (clip.box) {
      boxes.push([clip.box[0] - body.anchor_x + anchorX, clip.box[1] - body.anchor_y + anchorY, clip.box[2], clip.box[3]]);
    }
    const left = Math.min(...boxes.map((box) => box[0]));
    const top = Math.min(...boxes.map((box) => box[1]));
    clips[name] = {
      ...clip,
      box: boxes.length ? [left, top, Math.max(...boxes.map((box) => box[0] + box[2])) - left,
        Math.max(...boxes.map((box) => box[1] + box[3])) - top] : undefined,
    };
  }

  const blob = await new Promise<Blob>((resolve, reject) =>
    canvas.toBlob((result) => (result ? resolve(result) : reject(new Error("Could not build the sprite"))), "image/png"));
  return {
    src: URL.createObjectURL(blob), frame_w: frameW, frame_h: frameH, anchor_x: anchorX, anchor_y: anchorY,
    cols: body.cols, rows: body.rows, clips,
  };
}
