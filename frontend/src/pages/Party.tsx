import { useEffect, useState } from "react";
import { Users } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { HeadAvatar } from "../components/SheetSprite";
import { Button, Spinner, StatusBar, Window } from "../components/ui";
import { useSession } from "../state/session";
import type { Character } from "../types";

const MAX_COMPANIONS = 4;

/** Why a companion would stay out of the next hunt */
const outOfAction = (character: Character) =>
  !character.armed ? "No weapon equipped: stays out" : character.hp <= 0 ? "No HP: stays out" : "";

function Member({ character, note, action }: { character: Character; note?: string; action: React.ReactNode }) {
  return (
    <li className="party-row">
      <HeadAvatar head={character.head} className="side-avatar" />
      <div className="party-who">
        <strong>{character.name}</strong>
        <small className="muted">Lv. {character.level} · {character.job}</small>
        <StatusBar label="HP" value={character.hp} max={character.max_hp} color="var(--hp)" />
        {note && <small className="error-text">{note}</small>}
      </div>
      {action}
    </li>
  );
}

function PartyContent() {
  const { character, update } = useSession();
  const [all, setAll] = useState<Character[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    characters.list().then(setAll).catch(() => setError("Could not load the characters."));
  }, []);

  if (!character) return null;
  const others = (all ?? []).filter((other) => other.id !== character.id);
  const members = character.party.map((id) => others.find((other) => other.id === id)).filter((m): m is Character => !!m);
  const rest = others.filter((other) => !character.party.includes(other.id));
  const full = members.length >= MAX_COMPANIONS;

  const save = async (ids: number[]) => {
    setBusy(true);
    setError("");
    try {
      update(await characters.setParty(character.id, ids));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not save.");
    } finally {
      setBusy(false);
    }
  };
  const ids = members.map((member) => member.id);

  return (
    <GameLayout>
      <div className="page-content party-page">
        <Window title="Party" icon={Users} action={<span className="muted"><strong>{members.length + 1}</strong>/{MAX_COMPANIONS + 1}</span>}>
          <p className="muted">
            Your party fights beside you in hunts: you play each one on its own turn. The EXP is split between those left
            standing, the items go to {character.name}, and each companion brings one more monster.
          </p>
          <ul className="party-rows">
            <Member character={character} action={<span className="muted">Leader</span>} />
            {members.map((member) => (
              <Member key={member.id} character={member} note={outOfAction(member)}
                      action={<Button kind="secondary" disabled={busy} onClick={() => save(ids.filter((id) => id !== member.id))}>Remove</Button>} />
            ))}
          </ul>
        </Window>
        <Window title="Your other characters" icon={Users}>
          {!all && !error && <Spinner />}
          {all && !rest.length && <p className="muted">{others.length ? "Everyone is in the party." : "Create another character to form a party."}</p>}
          <ul className="party-rows">
            {rest.map((other) => (
              <Member key={other.id} character={other} note={outOfAction(other)}
                      action={<Button disabled={busy || full} onClick={() => save([...ids, other.id])}>Add</Button>} />
            ))}
          </ul>
          {error && <p className="error-text" role="alert">{error}</p>}
        </Window>
      </div>
    </GameLayout>
  );
}

export default function Party() {
  return <RequireCharacter><PartyContent /></RequireCharacter>;
}
