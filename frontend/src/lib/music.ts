/** Background music: assets/music/<track>.mp3, chosen by the screen and looped (docs/musicas.md). */
import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { useSession } from "../state/session";
import { useAudioOn, useAudioVolume } from "./audioSettings";
import { assetUrl } from "./format";

const TITLE_TRACK = "01";   // start page and character selection/creation
// the track of each map; a map that is not here is silent
const MAP_TRACKS: Record<string, string> = {
  training_grounds: "30", training_grounds_1f: "30", training_clearing: "30", training_clearing_2: "30", novice_island: "30", izlude: "26",   // Izlude's own theme, for its buildings too when they come
};
const TITLE_PATHS = ["/", "/characters", "/characters/new"];
const VOLUME = 0.4;         // the music at full, under the sound effects

const player = new Audio();
player.loop = true;
let playing: string | null = null;

/** Renders nothing: keeps the right track playing as the player moves around. */
export function Music(): null {
  const { pathname } = useLocation();
  const { character } = useSession();
  const [musicOn] = useAudioOn("music");
  const [loudness] = useAudioVolume("music");
  // every other screen (map, battle, profile, inventory...) plays the music of where the character is
  const mapId = pathname.startsWith("/map/") ? pathname.slice("/map/".length) : character?.current_map_id;
  const track = TITLE_PATHS.includes(pathname) ? TITLE_TRACK : (mapId && MAP_TRACKS[mapId]) || null;

  useEffect(() => { player.volume = VOLUME * loudness; }, [loudness]);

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
