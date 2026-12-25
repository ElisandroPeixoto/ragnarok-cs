import { useState } from "react";
import { Armchair, PersonStanding } from "lucide-react";
import { characters } from "../api/endpoints";
import { useSession } from "../state/session";

/** Sits the character down to recover HP, or stands them up: the button in the map's lower right corner. */
export function SitButton({ disabled = false, onError }: {
  disabled?: boolean; onError?: (message: string) => void;
}) {
  const { character, update } = useSession();
  const [busy, setBusy] = useState(false);
  if (!character) return null;
  const toggle = async () => {
    setBusy(true);
    try {
      update(await (character.sitting ? characters.stand(character.id) : characters.sit(character.id)));
    } catch {
      onError?.("Could not reach the server. Try again.");
    } finally {
      setBusy(false);
    }
  };
  const Icon = character.sitting ? PersonStanding : Armchair;
  return (
    <button type="button" className="pill sit-button" disabled={disabled || busy} onClick={toggle}
            onPointerDown={(event) => event.stopPropagation()}>
      <Icon size={16} aria-hidden />{character.sitting ? "Stand" : "Sit"}
    </button>
  );
}
