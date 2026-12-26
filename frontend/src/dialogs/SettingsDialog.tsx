import { Button, Dialog } from "../components/ui";
import { useAudioOn, useAudioVolume } from "../lib/audioSettings";
import { setMapZoom, useMapZoom, ZOOM_CHOICES } from "../lib/mapZoom";
import { useTheme } from "../lib/theme";

function Setting({ label, value, onToggle }: { label: string; value: string; onToggle: () => void }) {
  return (
    <div className="setting-row">
      <span>{label}</span>
      <Button kind="secondary" onClick={onToggle} aria-label={`${label}: ${value}`}>{value}</Button>
    </div>
  );
}

function Volume({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  const percent = Math.round(value * 100);
  return (
    <label className="setting-volume">
      <span>{label}</span>
      <input type="range" min={0} max={100} step={5} value={percent}
             onChange={(event) => onChange(Number(event.target.value) / 100)} />
      <output>{percent}%</output>
    </label>
  );
}

/** The game's settings: theme, sound effects, music, their volumes and the maps' zoom (each choice stays in this browser). */
export function SettingsDialog({ onClose }: { onClose: () => void }) {
  const [theme, toggleTheme] = useTheme();
  const [sounds, toggleSounds] = useAudioOn("sounds");
  const [music, toggleMusic] = useAudioOn("music");
  const [soundVolume, setSoundVolume] = useAudioVolume("sounds");
  const [musicVolume, setMusicVolume] = useAudioVolume("music");
  const zoom = useMapZoom();
  return (
    <Dialog title="Settings" onClose={onClose} actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="settings">
        <Setting label="Theme" value={theme === "dark" ? "Dark mode" : "Light mode"} onToggle={toggleTheme} />
        <Setting label="Sounds" value={sounds ? "On" : "Muted"} onToggle={toggleSounds} />
        <Volume label="Sounds volume" value={soundVolume} onChange={setSoundVolume} />
        <Setting label="Music" value={music ? "On" : "Muted"} onToggle={toggleMusic} />
        <Volume label="Music volume" value={musicVolume} onChange={setMusicVolume} />
        <div className="setting-row">
          <span>Map zoom</span>
          <div className="zoom-choices" role="group" aria-label="Default map zoom">
            {ZOOM_CHOICES.map((choice) => (
              <button key={choice} type="button" aria-pressed={zoom === choice} onClick={() => setMapZoom(choice)}>{choice}×</button>
            ))}
          </div>
        </div>
      </div>
    </Dialog>
  );
}
