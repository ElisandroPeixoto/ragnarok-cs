import { Button, Dialog } from "../components/ui";
import { useAudioOn } from "../lib/audioSettings";
import { useTheme } from "../lib/theme";

function Setting({ label, value, onToggle }: { label: string; value: string; onToggle: () => void }) {
  return (
    <div className="setting-row">
      <span>{label}</span>
      <Button kind="secondary" onClick={onToggle} aria-label={`${label}: ${value}`}>{value}</Button>
    </div>
  );
}

/** The game's settings: theme, sound effects and music (each choice stays in this browser). */
export function SettingsDialog({ onClose }: { onClose: () => void }) {
  const [theme, toggleTheme] = useTheme();
  const [sounds, toggleSounds] = useAudioOn("sounds");
  const [music, toggleMusic] = useAudioOn("music");
  return (
    <Dialog title="Settings" onClose={onClose} actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="settings">
        <Setting label="Theme" value={theme === "dark" ? "Dark mode" : "Light mode"} onToggle={toggleTheme} />
        <Setting label="Sounds" value={sounds ? "On" : "Muted"} onToggle={toggleSounds} />
        <Setting label="Music" value={music ? "On" : "Muted"} onToggle={toggleMusic} />
      </div>
    </Dialog>
  );
}
