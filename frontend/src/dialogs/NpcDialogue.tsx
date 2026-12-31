import { useEffect, useState, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, MessageCircle, X } from "lucide-react";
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
export function NpcDialogue({ characterId, dialogue, offer, onClose }: {
  characterId: number; dialogue: Dialogue; onClose: () => void;
  /** an NPC who also does something for the player starts by asking which of the two they want */
  offer?: { greeting: string; label: string; icon: ReactNode; go: () => void; disabled?: string };
}) {
  const { update } = useSession();
  const [page, setPage] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [received, setReceived] = useState("");
  const [notice, setNotice] = useState("");   // what reaching the end did to a quest
  const last = page === dialogue.pages.length - 1;
  const [talking, setTalking] = useState(false);
  const choosing = !!offer && !talking;

  const back = () => setPage((current) => Math.max(0, current - 1));
  const next = async () => {
    if (notice || (last && !dialogue.quest)) return onClose();
    if (!last) return setPage(page + 1);
    setBusy(true);
    setError("");
    try {
      const reply = await characters.finishDialogue(characterId, dialogue.npc);
      update(reply.character);
      setReceived(reply.received ?? "");
      if (reply.started) setNotice(`New quest: ${reply.started.title}`);
      else if (reply.updated) setNotice(`Quest updated: ${reply.updated.objective}`);
      else if (reply.completed) {
        const reward = reply.exp ? ` (+${reply.exp} EXP)` : "";
        const level = reply.level_up ? ` Level up: ${reply.level_up}!` : "";
        setNotice(`Quest completed: ${reply.completed.title}${reward}.${level}`);
      } else onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not update the quest.");
    }
    setBusy(false);
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowRight" && !last && !choosing) setPage(page + 1);
      if (event.key === "ArrowLeft") back();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [page, last, choosing, onClose]);

  return (
    <div className="overlay npc-dialogue" role="dialog" aria-modal="true" aria-label={`Talking to ${dialogue.npc}`}>
      <img className="npc-art" src={assetUrl(dialogue.art)} alt={dialogue.npc} draggable={false} />
      <div className="npc-speech">
        <button type="button" className="icon-btn npc-close" onClick={onClose} title="Close" aria-label="Close"><X size={18} /></button>
        <h3>{dialogue.npc}</h3>
        {choosing ? (
          <>
            <p>{offer.greeting}{offer.disabled && <><br /><small>{offer.disabled}</small></>}</p>
            <div className="npc-choices">
              <Button kind="secondary" onClick={() => setTalking(true)}><MessageCircle size={16} /> Talk</Button>
              <Button onClick={offer.go} disabled={!!offer.disabled}>{offer.icon} {offer.label}</Button>
            </div>
          </>
        ) : (<>
          <p aria-live="polite">{marked(dialogue.pages[page])}</p>
          {received && <p className="npc-quest">You received: <strong>{received}</strong></p>}
          {notice && <p className="npc-quest"><strong>{notice}</strong></p>}
          {error && <p className="error-text" role="alert">{error}</p>}
          <div className="npc-pages">
            <Button kind="secondary" disabled={page === 0 || !!notice} onClick={back}><ChevronLeft size={16} /> Back</Button>
            <span className="muted">{page + 1}/{dialogue.pages.length}</span>
            <Button disabled={busy} onClick={next}>
              {notice || (last && !dialogue.quest) ? "Close" : !last ? <>Next <ChevronRight size={16} /></> : dialogue.action === "advance" ? "Complete" : "Accept"}
            </Button>
          </div>
        </>)}
      </div>
    </div>
  );
}
