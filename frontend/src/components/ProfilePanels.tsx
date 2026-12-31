import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Info, Zap } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { assetUrl } from "../lib/format";
import { useSession } from "../state/session";
import type { AttributeId, Attributes, Character, CharacterSkill } from "../types";
import { Button, Dialog, Window } from "./ui";

const ATTRIBUTES: { id: AttributeId; name: string }[] = [
  { id: "str", name: "Strength" }, { id: "agi", name: "Agility" }, { id: "vit", name: "Vitality" },
  { id: "int", name: "Intelligence" }, { id: "dex", name: "Dexterity" }, { id: "luk", name: "Luck" },
];
const MIN_ATTRIBUTE = 1;
const MAX_ATTRIBUTE = 99;

/** The arrows change a draft; Apply saves it. Saved points can only be taken back after Edit. */
export function AttributesPanel({ character }: { character: Character }) {
  const { update } = useSession();
  const saved = character.attributes;
  const [draft, setDraft] = useState<Attributes>(saved);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  // only a real change of the saved values resets the draft (the character is refetched while resting)
  const savedKey = ATTRIBUTES.map(({ id }) => saved[id]).join(",");
  useEffect(() => {
    setDraft(saved);
    setEditing(false);
  }, [character.id, savedKey]); // eslint-disable-line react-hooks/exhaustive-deps

  const spent = ATTRIBUTES.reduce((total, { id }) => total + draft[id] - saved[id], 0);
  const free = character.attribute_points - spent;
  const changed = ATTRIBUTES.some(({ id }) => draft[id] !== saved[id]);
  const change = (id: AttributeId, step: number) => setDraft((current) => ({ ...current, [id]: current[id] + step }));

  const apply = async () => {
    setBusy(true);
    setError("");
    try {
      update(await characters.setAttributes(character.id, draft));
      setEditing(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not save.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Window title="Attributes" icon={Info} className="grow" bodyClassName="attributes"
            action={<span className="muted">Points: <strong>{free}</strong></span>}>
      {ATTRIBUTES.map(({ id, name }) => (
        <div key={id} className="attribute-row">
          <span title={name}><strong>{id.toUpperCase()}</strong> <small className="muted">{name}</small></span>
          <div className="stepper">
            <button type="button" className="step" aria-label={`Lower ${name}`}
                    disabled={busy || draft[id] <= (editing ? MIN_ATTRIBUTE : saved[id])} onClick={() => change(id, -1)}>
              <ChevronLeft size={16} />
            </button>
            <span className={draft[id] !== saved[id] ? "stepper-value changed" : "stepper-value"}>{draft[id]}</span>
            <button type="button" className="step" aria-label={`Raise ${name}`}
                    disabled={busy || free <= 0 || draft[id] >= MAX_ATTRIBUTE} onClick={() => change(id, 1)}>
              <ChevronRight size={16} />
            </button>
          </div>
        </div>
      ))}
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

export function StatusPanel({ character }: { character: Character }) {
  const s = character.stats;
  // the value, with what the equipment adds to it beside it
  const geared = (stat: keyof typeof s) => {
    const bonus = character.gear_bonus[stat];
    return bonus ? `${s[stat]} (+${bonus})` : s[stat];
  };
  const rows: [string, React.ReactNode][] = [
    ["Max HP", s.max_hp], ["Base AP", character.base_ap], ["MP", character.base_mp], ["HP Regen", `${s.hp_regen} / 5s`], ["ASPD", s.aspd],
    ["Attack", s.attack], ["Long Range Attack", s.long_range_attack], ["Magic Attack", s.magic_attack],
    ["Defense", geared("defense")], ["Magic Defense", geared("magic_defense")], ["Cast Time", `-${s.cast_reduction}%`],
    ["Critical Chance", `${s.critical}%`], ["Hit", s.hit], ["Flee", geared("flee")],
  ];
  return (
    <Window title="Status" icon={Info} className="grow">
      <dl className="stat-list">
        {rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
      </dl>
    </Window>
  );
}

export function SkillsPanel({ character }: { character: Character }) {
  const [selected, setSelected] = useState<string | null>(null);
  const [details, setDetails] = useState<CharacterSkill | null>(null);
  const skill = character.skills.find((entry) => entry.name === selected);
  return (
    <Window title="Skills" icon={Zap} className="skills-window" bodyClassName="skills-body">
      <div className="skill-list">
        {character.skills.map((entry) => (
          <button type="button" key={entry.name}
                  className={`skill-card ${selected === entry.name ? "selected" : ""} ${entry.max_level && !entry.level ? "unlearned" : ""}`}
                  aria-pressed={selected === entry.name} onClick={() => setSelected(entry.name)}>
            <span className="skill-icon" style={{ backgroundImage: `url(${assetUrl(entry.icon)})` }} />
            <span className="skill-info">
              <span className="skill-name">{entry.name}</span>
              <span className="skill-meta"><small>{entry.max_level ? `Lv ${entry.level}/${entry.max_level}` : ""}</small><span className="ap-badge">{entry.target === "passive" ? "Passive" : `${entry.ap_cost} AP`}</span></span>
            </span>
          </button>
        ))}
      </div>
      <button type="button" className="icon-btn skills-details" title="Details" aria-label="Details"
              disabled={!skill} onClick={() => setDetails(skill ?? null)}>
        <Info size={20} />
      </button>
      {details && (
        <Dialog title={details.name} onClose={() => setDetails(null)}
                actions={<Button onClick={() => setDetails(null)}>Close</Button>}>
          <p>{details.description}</p>
          <dl className="stat-list">
            {details.target === "passive" ? <div><dt>Type</dt><dd>Passive (always on)</dd></div>
              : <div><dt>AP cost</dt><dd>{details.ap_cost}</dd></div>}
            {details.damage > 0 && ["Heal", "Detoxify"].includes(details.name) &&
              <div><dt>Healing</dt><dd>{details.damage}% of Magic Attack</dd></div>}
            {details.damage > 0 && !["Heal", "Detoxify"].includes(details.name) && <>
              <div><dt>Damage</dt><dd>{details.damage}% of {details.spell ? "Magic Attack" : "Attack"}</dd></div>
              <div><dt>Your {details.spell ? "Magic Attack" : "Attack"}</dt><dd>{details.spell ? character.stats.magic_attack : character.stats.attack} (before the target's {details.spell ? "Magic Defense" : "Defense"})</dd></div>
            </>}
            {details.target === "enemy" && <div><dt>Range</dt><dd>{details.range} {details.range === 1 ? "tile" : "tiles"}{details.spell || ["Double Strafe", "Arrow Shower"].includes(details.name) ? "" : ", in a straight line"}</dd></div>}
            {details.target === "ground" && <div><dt>Target</dt><dd>A free tile up to {details.range} tiles away</dd></div>}
            {details.target === "area" && <div><dt>Range</dt><dd>Every tile around you</dd></div>}
            {details.target === "self" && <div><dt>Target</dt><dd>Yourself</dd></div>}
            {details.target === "ally" && <div><dt>Target</dt><dd>Yourself or a companion</dd></div>}
            {details.target === "allies" && <div><dt>Target</dt><dd>The whole party</dd></div>}
          </dl>
        </Dialog>
      )}
    </Window>
  );
}
