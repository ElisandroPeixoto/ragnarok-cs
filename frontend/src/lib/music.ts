/** Background music: assets/music/<track>.mp3, chosen by the screen and looped (docs/musicas.md). */
import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { useSession } from "../state/session";
import { useAudioOn } from "./audioSettings";
import { assetUrl } from "./format";

const TITLE_TRACK = "01";   // start page and character selection/creation
// the track of each map; a map that is not here is silent
const MAP_TRACKS: Record<string, string> = {
  training_grounds: "30", training_grounds_1f: "30", training_grounds_2f: "30", academy: "30", academy_square: "30", academy_port: "30", academy_lighthouse: "30",
  training_field_1: "30", training_field_2: "30", training_field_3: "30",
};
const TITLE_PATHS = ["/", "/characters", "/characters/new"];
const VOLUME = 0.4;         // under the sound effects

const player = new Audio();
player.loop = true;
player.volume = VOLUME;
let playing: string | null = null;

/** Renders nothing: keeps the right track playing as the player moves around. */
export function Music(): null {
  const { pathname } = useLocation();
  const { character } = useSession();
  const [musicOn] = useAudioOn("music");
  // every other screen (map, battle, profile, inventory...) plays the music of where the character is
  const mapId = pathname.startsWith("/map/") ? pathname.slice("/map/".length) : character?.current_map_id;
  const track = TITLE_PATHS.includes(pathname) ? TITLE_TRACK : (mapId && MAP_TRACKS[mapId]) || null;

  useEffect(() => {
    if (!musicOn || !track) { player.pause(); return; }
    if (playing !== track) {
      playing = track;
      player.src = assetUrl(`music/${track}.mp3`)!;
    }
    const start = () => { player.play().catch(() => {}); };
    start();
    // browsers only let a page play after the player touches it: try again on the first click or key
    window.addEventListener("pointerdown", start);
    window.addEventListener("keydown", start);
    return () => {
      window.removeEventListener("pointerdown", start);
      window.removeEventListener("keydown", start);
    };
  }, [track, musicOn]);

  return null;
}
