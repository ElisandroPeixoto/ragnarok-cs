import { useState } from "react";
import { MapPin, Pin, ScrollText } from "lucide-react";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Button, Window } from "../components/ui";
import { QuestDialog } from "../dialogs/QuestDialog";
import { useSession } from "../state/session";

const FILTERS = [["active", "In Progress"], ["completed", "Completed"]] as const;

/** The quests in progress and the completed ones: choosing one opens its details */
function QuestLog() {
  const quests = useSession().character!.quest_log;
  const [openId, setOpenId] = useState("");
  const open = quests.find((quest) => quest.id === openId);
  const [filter, setFilter] = useState<(typeof FILTERS)[number][0]>("active");
  const shown = quests.filter((quest) => quest.status === filter);

  return (
    <GameLayout>
      <div className="page-content quests-page">
        <Window title="Quests" icon={ScrollText}>
          <div className="quest-filters" role="group" aria-label="Show quests">
            {FILTERS.map(([value, label]) => (
              <Button key={value} kind={filter === value ? undefined : "secondary"} aria-pressed={filter === value}
                      onClick={() => setFilter(value)}>
                {label} ({quests.filter((quest) => quest.status === value).length})
              </Button>
            ))}
          </div>
          {!shown.length && <p className="muted">{filter === "active" ? "No quests in progress." : "No completed quests yet."}</p>}
          <ul className="quest-rows">
            {shown.map((quest) => (
              <li key={quest.id}>
                <button type="button" className={`quest-row ${quest.status === "completed" ? "completed" : ""}`} onClick={() => setOpenId(quest.id)}>
                  <span className="quest-head">
                    <strong>{quest.pinned && <Pin size={14} aria-label="Pinned" />} {quest.title}</strong>
                    <span className="quest-status">{quest.status === "completed" ? "Completed" : "In progress"}</span>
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
