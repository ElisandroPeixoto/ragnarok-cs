import { useState } from "react";
import { characters } from "../api/endpoints";
import { useSession } from "../state/session";
import { Button } from "./ui";

/** Sits the character down to recover HP, or stands them up. */
export function SitButton({ disabled = false, kind = "bevel", onError }: {
  disabled?: boolean; kind?: "bevel" | "secondary"; onError?: (message: string) => void;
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
  return <Button kind={kind} disabled={disabled || busy} onClick={toggle}>{character.sitting ? "Stand" : "Sit"}</Button>;
}
