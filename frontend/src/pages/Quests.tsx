import { useEffect, useState } from "react";
import { ScrollText } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Spinner, Window } from "../components/ui";
import { useSession } from "../state/session";
import type { Quest } from "../types";

function QuestLog() {
  const characterId = useSession().character!.id;
  const [quests, setQuests] = useState<Quest[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    characters.quests(characterId).then(setQuests)
      .catch((e) => setError(e instanceof ApiError ? e.detail : "Could not load the quests."));
  }, [characterId]);

  return (
    <GameLayout>
      <div className="page-content quests-page">
        <Window title="Quests" icon={ScrollText}>
          {error && <p className="error-text" role="alert">{error}</p>}
          {!quests && !error && <Spinner />}
          {quests && !quests.length && <p className="muted">No quests yet.</p>}
          <ul className="quest-rows">
            {quests?.map((quest) => (
              <li key={quest.id} className="quest-row">
                <div className="quest-head">
                  <strong>{quest.title}</strong>
                  <span className="quest-status">In progress</span>
                </div>
                <p>{quest.description}</p>
                <small className="muted">Given by the {quest.giver}</small>
              </li>
            ))}
          </ul>
        </Window>
      </div>
    </GameLayout>
  );
}

export default function Quests() {
  return <RequireCharacter><QuestLog /></RequireCharacter>;
}
