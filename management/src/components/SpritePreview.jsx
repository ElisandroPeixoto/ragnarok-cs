import { useEffect, useState } from "react";
import { assetUrl } from "../api.js";

// Plays one clip of a sprite sheet: the sheet is a grid of frame_w x frame_h cells, one row per clip; the frames
// advance at the clip's fps (looping clips restart, the others hold the last frame). A character is a body sheet with a
// `head` sheet on top: same clips, both laid out around the feet (anchor_x, anchor_y).
export default function SpritePreview({ sheet, head, clip, scale = 1, className = "" }) {
  const clipData = sheet?.clips?.[clip] ?? Object.values(sheet?.clips ?? {})[0];
  const [frame, setFrame] = useState(0);

  useEffect(() => {
    setFrame(0);
    if (!clipData || clipData.frames <= 1) return undefined;
    const timer = setInterval(() => {
      setFrame((current) => {
        if (current + 1 < clipData.frames) return current + 1;
        return clipData.loop === false ? current : 0;
      });
    }, 1000 / (clipData.fps || 8));
    return () => clearInterval(timer);
  }, [sheet, clip]);  // eslint-disable-line react-hooks/exhaustive-deps

  if (!sheet || !clipData) {
    return <div className={`sprite-missing ${className}`}>no sheet</div>;
  }
  const style = (layer, data, column) => {
    const width = layer.frame_w * scale;
    const height = layer.frame_h * scale;
    return {
      width,
      height,
      backgroundImage: `url(${assetUrl(layer.src)})`,
      backgroundSize: `${layer.cols * width}px ${layer.rows * height}px`,
      backgroundPosition: `-${column * width}px -${data.row * height}px`,
    };
  };
  const headClip = head?.clips?.[clip] ?? head?.clips?.stand_s;
  if (!headClip) {
    return <div className={`sprite ${className}`} style={style(sheet, clipData, frame)} />;
  }
  const [dx, dy] = clipData.head_offset?.[frame] ?? [0, 0];
  return (
    <div className={`sprite ${className}`} style={{ ...style(sheet, clipData, frame), position: "relative" }}>
      <div className="sprite" style={{
        ...style(head, headClip, Math.min(frame, headClip.frames - 1)),
        position: "absolute",
        left: (sheet.anchor_x - head.anchor_x + dx) * scale,
        top: (sheet.anchor_y - head.anchor_y + dy) * scale,
      }} />
    </div>
  );
}

// The clip that best shows a sheet standing still: the front pose for players, idle facing the viewer for monsters
export function defaultClip(sheet) {
  const clips = sheet?.clips ?? {};
  return ["stand_s", "idle_sw", "idle_se"].find((name) => name in clips) ?? Object.keys(clips)[0];
}
