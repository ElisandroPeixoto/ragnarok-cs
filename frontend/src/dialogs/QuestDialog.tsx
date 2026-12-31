import { useState } from "react";
import { Pin, PinOff } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { Button, Dialog } from "../components/ui";
import { useSession } from "../state/session";
import type { Character, Quest } from "../types";

/** A quest's details, where it can be pinned to the map or given up (the Quests page and the map's pinned titles) */
export function QuestDialog({ quest, onClose }: { quest: Quest; onClose: () => void }) {
  const { character, update } = useSession();
  const [giveUp, setGiveUp] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const change = async (request: Promise<Character>) => {
    setBusy(true);
    setError("");
    try {
      update(await request);
      if (giveUp) onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not change the quest.");
    }
    setBusy(false);
  };

  if (giveUp) {
    return (
      <Dialog title="Give up this quest?" onClose={() => setGiveUp(false)}
              actions={<>
                <Button kind="secondary" onClick={() => setGiveUp(false)}>Keep it</Button>
                <Button disabled={busy} onClick={() => change(characters.dropQuest(character!.id, quest.id))}>Give up</Button>
              </>}>
        <p>The quest will be removed. To take it again, speak with whoever gave it to you.</p>
        {error && <p className="error-text" role="alert">{error}</p>}
      </Dialog>
    );
  }
  return (
    <Dialog title={quest.title} onClose={onClose} wide
            actions={<>
              {quest.status === "active" && <>
              <Button kind="secondary" disabled={busy} onClick={() => change(characters.pinQuest(character!.id, quest.id, !quest.pinned))}>
                {quest.pinned ? <><PinOff size={14} /> Unpin</> : <><Pin size={14} /> Pin</>}
              </Button>
              <Button kind="secondary" disabled={busy} onClick={() => setGiveUp(true)}>Give up</Button>
              </>}
              <Button onClick={onClose}>Close</Button>
            </>}>
      <p>{quest.description}</p>
      <div className="quest-objective">
        <p><strong>Step:</strong> {quest.step} of {quest.steps}</p>
        <p><strong>Objective:</strong> {quest.objective}</p>
        <p><strong>Location:</strong> {quest.where}</p>
        {quest.goals.length > 0 && (
          <ul className="quest-goals">
            {quest.goals.map((goal) => (
              <li key={goal.label} className={goal.have >= goal.need ? "met" : undefined}>{goal.label}: {goal.have}/{goal.need}</li>
            ))}
          </ul>
        )}
        {quest.ready && quest.goals.length > 0 && <p><strong>Done! Speak with whoever asked for it.</strong></p>}
      </div>
      <small className="muted">{quest.status === "completed" ? "Completed" : "In progress"} · Given by: {quest.giver} · {quest.map}</small>
      {error && <p className="error-text" role="alert">{error}</p>}
    </Dialog>
  );
}
