import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { Button } from "../components/ui";
import { assetUrl } from "../lib/format";
import { useSession } from "../state/session";
import type { Dialogue } from "../types";

/** A line with its **highlighted** names */
const marked = (text: string) => text.split("**").map((part, i) => (i % 2 ? <strong key={i} className="npc-name">{part}</strong> : part));

/** Talking to an NPC: their art at the bottom of the screen and what they say beside it, a page at a time. Reaching the
 *  end tells the backend, which starts the dialogue's quest; closing before that does not. */
export function NpcDialogue({ characterId, dialogue, onClose }: {
  characterId: number; dialogue: Dialogue; onClose: () => void;
}) {
  const { update } = useSession();
  const [page, setPage] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [started, setStarted] = useState("");
  const last = page === dialogue.pages.length - 1;

  const back = () => setPage((current) => Math.max(0, current - 1));
  const next = async () => {
    if (started || (last && !dialogue.quest)) return onClose();
    if (!last) return setPage(page + 1);
    setBusy(true);
    setError("");
    try {
      const reply = await characters.finishDialogue(characterId, dialogue.npc);
      update(reply.character);
      if (reply.started) setStarted(reply.started.title);
      else onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not start the quest.");
    }
    setBusy(false);
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowRight" && !last) setPage(page + 1);
      if (event.key === "ArrowLeft") back();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [page, last, onClose]);

  return (
    <div className="overlay npc-dialogue" role="dialog" aria-modal="true" aria-label={`Talking to ${dialogue.npc}`}>
      <img className="npc-art" src={assetUrl(dialogue.art)} alt={dialogue.npc} draggable={false} />
      <div className="npc-speech">
        <button type="button" className="icon-btn npc-close" onClick={onClose} title="Close" aria-label="Close"><X size={18} /></button>
        <h3>{dialogue.npc}</h3>
        <p aria-live="polite">{marked(dialogue.pages[page])}</p>
        {started && <p className="npc-quest">New quest: <strong>{started}</strong></p>}
        {error && <p className="error-text" role="alert">{error}</p>}
        <div className="npc-pages">
          <Button kind="secondary" disabled={page === 0 || !!started} onClick={back}><ChevronLeft size={16} /> Back</Button>
          <span className="muted">{page + 1}/{dialogue.pages.length}</span>
          <Button disabled={busy} onClick={next}>
            {started || (last && !dialogue.quest) ? "Close" : last ? "Accept" : <>Next <ChevronRight size={16} /></>}
          </Button>
        </div>
      </div>
    </div>
  );
}
