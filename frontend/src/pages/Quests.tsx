import { useState } from "react";
import { MapPin, Pin, PinOff, ScrollText } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Button, Dialog, Window } from "../components/ui";
import { useSession } from "../state/session";
import type { Character } from "../types";

/** The quests in progress: choosing one opens its details, where it can be pinned to the map or given up */
function QuestLog() {
  const { character, update } = useSession();
  const [openId, setOpenId] = useState("");
  const [giveUp, setGiveUp] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const quests = character!.quest_log;
  const open = quests.find((quest) => quest.id === openId);

  const close = () => {
    setOpenId("");
    setGiveUp(false);
    setError("");
  };
  const change = async (request: Promise<Character>) => {
    setBusy(true);
    setError("");
    try {
      update(await request);
      if (giveUp) close();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not change the quest.");
    }
    setBusy(false);
  };

  return (
    <GameLayout>
      <div className="page-content quests-page">
        <Window title="Quests" icon={ScrollText}>
          {!quests.length && <p className="muted">No quests yet.</p>}
          <ul className="quest-rows">
            {quests.map((quest) => (
              <li key={quest.id}>
                <button type="button" className="quest-row" onClick={() => setOpenId(quest.id)}>
                  <span className="quest-head">
                    <strong>{quest.pinned && <Pin size={14} aria-label="Pinned" />} {quest.title}</strong>
                    <span className="quest-status">In progress</span>
                  </span>
                  <small className="muted">Given by: {quest.giver}</small>
                  <small className="muted quest-map"><MapPin size={12} aria-hidden /> {quest.map}</small>
                </button>
              </li>
            ))}
          </ul>
        </Window>
      </div>
      {open && !giveUp && (
        <Dialog title={open.title} onClose={close}
                actions={<>
                  <Button kind="secondary" disabled={busy} onClick={() => change(characters.pinQuest(character!.id, open.id, !open.pinned))}>
                    {open.pinned ? <><PinOff size={14} /> Unpin</> : <><Pin size={14} /> Pin</>}
                  </Button>
                  <Button kind="secondary" disabled={busy} onClick={() => setGiveUp(true)}>Give up</Button>
                  <Button onClick={close}>Close</Button>
                </>}>
          <p>{open.description}</p>
          <small className="muted">In progress · Given by: {open.giver} · {open.map}</small>
          {error && <p className="error-text" role="alert">{error}</p>}
        </Dialog>
      )}
      {open && giveUp && (
        <Dialog title="Give up this quest?" onClose={() => setGiveUp(false)}
                actions={<>
                  <Button kind="secondary" onClick={() => setGiveUp(false)}>Keep it</Button>
                  <Button disabled={busy} onClick={() => change(characters.dropQuest(character!.id, open.id))}>Give up</Button>
                </>}>
          <p>The quest will be removed. To take it again, speak with whoever gave it to you.</p>
          {error && <p className="error-text" role="alert">{error}</p>}
        </Dialog>
      )}
    </GameLayout>
  );
}

export default function Quests() {
  return <RequireCharacter><QuestLog /></RequireCharacter>;
}
