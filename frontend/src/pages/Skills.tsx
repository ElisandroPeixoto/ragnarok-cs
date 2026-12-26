import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Zap } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Button, Window } from "../components/ui";
import { assetUrl } from "../lib/format";
import { useSession } from "../state/session";
import type { Character, CharacterSkill } from "../types";

type Levels = Record<string, number>;

const savedLevels = (character: Character): Levels =>
  Object.fromEntries(character.skills.filter((skill) => skill.max_level).map((skill) => [skill.name, skill.level]));

function SkillRow({ skill, level, free, busy, floor, onChange }: {
  skill: CharacterSkill; level: number; free: number; busy: boolean; floor: number; onChange: (step: number) => void;
}) {
  const passive = skill.target === "passive";
  return (
    <li className={`skill-row ${level || !skill.max_level ? "" : "unlearned"}`}>
      <span className="skill-icon" style={{ backgroundImage: `url(${assetUrl(skill.icon)})` }} />
      <div className="skill-text">
        <div className="skill-title">
          <strong>{skill.name}</strong>
          <span className="ap-badge">{passive ? "Passive" : `${skill.ap_cost} AP`}</span>
        </div>
        <p>{skill.description}</p>
        {level > 0 && <p className="skill-now">Lv {level}: {skill.effects[level - 1]}</p>}
        {level > 0 && level < skill.max_level && <p className="skill-next">Next: {skill.effects[level]}</p>}
        {!level && skill.max_level > 0 && <p className="skill-next">Not learned. Lv 1: {skill.effects[0]}</p>}
      </div>
      {skill.max_level ? (
        <div className="stepper">
          <button type="button" className="step" aria-label={`Lower ${skill.name}`}
                  disabled={busy || level <= floor} onClick={() => onChange(-1)}>
            <ChevronLeft size={16} />
          </button>
          <span className={level !== skill.level ? "stepper-value changed" : "stepper-value"}>{level}/{skill.max_level}</span>
          <button type="button" className="step" aria-label={`Raise ${skill.name}`}
                  disabled={busy || free <= 0 || level >= skill.max_level} onClick={() => onChange(1)}>
            <ChevronRight size={16} />
          </button>
        </div>
      ) : <span className="muted">Innate</span>}
    </li>
  );
}

/** Like the attributes: the arrows change a draft, Apply saves it, and saved points only come back after Edit. */
function SkillTree({ character }: { character: Character }) {
  const { update } = useSession();
  const saved = savedLevels(character);
  const [draft, setDraft] = useState<Levels>(saved);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  // only a real change of the saved levels resets the draft (the character is refetched while resting)
  const savedKey = JSON.stringify(saved);
  useEffect(() => {
    setDraft(saved);
    setEditing(false);
  }, [character.id, savedKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const names = Object.keys(saved);
  const free = character.skill_points - names.reduce((total, name) => total + (draft[name] ?? 0) - saved[name], 0);
  const changed = names.some((name) => draft[name] !== saved[name]);

  const apply = async () => {
    setBusy(true);
    setError("");
    try {
      update(await characters.setSkills(character.id, draft));
      setEditing(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not save.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Window title="Skills" icon={Zap} action={<span className="muted">Points: <strong>{free}</strong></span>}>
      <p className="muted">1 point per level. A skill works in battle from level 1 and grows stronger with each level.</p>
      {!names.length && <p className="muted">The {character.job} has no skills to learn yet.</p>}
      <ul className="skill-rows">
        {character.skills.map((skill) => (
          <SkillRow key={skill.name} skill={skill} level={skill.max_level ? draft[skill.name] ?? skill.level : 0}
                    free={free} busy={busy} floor={editing ? 0 : skill.level}
                    onChange={(step) => setDraft((current) => ({ ...current, [skill.name]: current[skill.name] + step }))} />
        ))}
      </ul>
      {error && <p className="error-text" role="alert">{error}</p>}
      <div className="row">
        <Button disabled={busy || !changed} onClick={apply}>Apply</Button>
        <Button kind="secondary" disabled={busy} onClick={() => { setDraft(saved); setEditing(!editing); }}>
          {editing ? "Cancel" : "Edit"}
        </Button>
      </div>
    </Window>
  );
}

function SkillsContent() {
  const { character } = useSession();
  if (!character) return null;
  return (
    <GameLayout>
      <div className="page-content skills-page">
        <SkillTree key={character.id} character={character} />
      </div>
    </GameLayout>
  );
}

export default function Skills() {
  return <RequireCharacter><SkillsContent /></RequireCharacter>;
}
