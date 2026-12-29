import { useState } from "react";
import { MapPin, Pin, ScrollText } from "lucide-react";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Window } from "../components/ui";
import { QuestDialog } from "../dialogs/QuestDialog";
import { useSession } from "../state/session";

/** The quests in progress: choosing one opens its details */
function QuestLog() {
  const quests = useSession().character!.quest_log;
  const [openId, setOpenId] = useState("");
  const open = quests.find((quest) => quest.id === openId);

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
      {open && <QuestDialog quest={open} onClose={() => setOpenId("")} />}
    </GameLayout>
  );
}

export default function Quests() {
  return <RequireCharacter><QuestLog /></RequireCharacter>;
}
