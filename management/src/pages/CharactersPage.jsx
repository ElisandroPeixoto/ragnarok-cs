import { useEffect, useMemo, useState } from "react";
import Window, { EmptyState, Section } from "../components/Window.jsx";
import { UsersIcon } from "../components/Icons.jsx";
import { scrollToDetails } from "../components/scrollToDetails.js";
import SpritePreview, { defaultClip } from "../components/SpritePreview.jsx";
import { NumberField, SaveBar, SelectField, StatRow, TextField, changedFields } from "../components/Fields.jsx";
import { api, formatZeny } from "../api.js";

const EDITABLE = ["name", "job", "level", "zeny", "hp", "max_sp", "current_map_id"];

const POINTS_PER_LEVEL = 3; // keep it in sync with backend/core/attributes.py

/** What saving this level does to the attribute points (the backend does it; this only tells before saving) */
function pointsPreview(character, level) {
  const total = POINTS_PER_LEVEL * (Math.min(99, Math.max(1, Math.trunc(level))) - 1);
  const spent = POINTS_PER_LEVEL * (character.level - 1) - character.attribute_points;
  if (spent > total) return `${total} free points: the ${spent} spent don't fit, so every attribute goes back to 1`;
  return `${total - spent} free points after saving (${total} in all, ${spent} spent)`;
}

const draftOf = (character) => Object.fromEntries(EDITABLE.map((key) => [key, character[key]]));

// Characters: the list on the left, the selected character's sheet on the right
export default function CharactersPage({ characters, setCharacters, options, sheets, jobs, notify }) {
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState(characters[0]?.id ?? null);
  const visible = useMemo(() => {
    const text = query.trim().toLowerCase();
    return characters.filter((character) =>
      !text || character.name.toLowerCase().includes(text) || character.job.toLowerCase().includes(text));
  }, [characters, query]);
  const selected = characters.find((character) => character.id === selectedId) ?? null;

  return (
    <div className="page-grid">
      <Window icon={<UsersIcon />} title="Characters" subtitle="Every character in the game"
              actions={<span className="counter">{characters.length}</span>}>
        <div className="search">
          <input placeholder="Search by name or class…" value={query} onChange={(e) => setQuery(e.target.value)} />
        </div>
        <p className="note">Accounts are not in the game yet; every character is listed here.</p>
        <table className="table">
          <thead>
            <tr><th>Name</th><th>Class</th><th>Level</th><th>Zeny</th><th>Map</th></tr>
          </thead>
          <tbody>
            {visible.map((character) => (
              <tr key={character.id} className={character.id === selectedId ? "selected" : ""}
                  onClick={() => { setSelectedId(character.id); scrollToDetails(); }}>
                <td><strong>{character.name}</strong><span className="muted"> #{character.id}</span></td>
                <td>{character.job}</td>
                <td>{character.level}</td>
                <td>{formatZeny(character.zeny)}</td>
                <td>{character.current_map}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {visible.length === 0 && <EmptyState>No character matches the search.</EmptyState>}
      </Window>

      {selected ? (
        <CharacterDetails key={selected.id} character={selected} options={options} sheets={sheets} jobs={jobs}
                          notify={notify}
                          onSaved={(saved) => setCharacters((list) => list.map((c) => (c.id === saved.id ? saved : c)))} />
      ) : (
        <Window title="Character Details"><EmptyState>Select a character.</EmptyState></Window>
      )}
    </div>
  );
}

function CharacterDetails({ character, options, sheets, jobs, notify, onSaved }) {
  const [draft, setDraft] = useState(() => draftOf(character));
  const [saving, setSaving] = useState(false);
  useEffect(() => setDraft(draftOf(character)), [character]);

  const saved = draftOf(character);
  const changes = changedFields(saved, draft);
  const dirty = Object.keys(changes).length > 0;
  const set = (key) => (value) => setDraft((current) => ({ ...current, [key]: value }));
  const job = jobs.find((entry) => entry.name === draft.job);
  const sheet = job ? sheets[`characters/${job.sheet}_${character.gender}`] : null;

  async function save() {
    setSaving(true);
    try {
      const result = await api.updateCharacter(character.id, changes);
      onSaved(result);
      notify(`${result.name} saved.`);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Window id="details" className="details" title="Character Details" subtitle={`Character #${character.id}`}
            footer={<><span>Total EXP {character.exp.toLocaleString()}</span><span>RAGNAROK CHAOS SAGA</span></>}>
      <div className="details-hero">
        <div className="portrait">
          <SpritePreview sheet={sheet} head={sheets[`characters/${character.head}`]} clip={defaultClip(sheet)} scale={1.4} />
        </div>
        <div className="hero-stats">
          <StatRow label="Level" value={character.level} />
          <StatRow label="Attribute points"
                   value={`${character.attribute_points} free of ${POINTS_PER_LEVEL * (character.level - 1)}`} />
          <StatRow label="EXP in level" value={`${character.exp_progress} / ${character.exp_needed || "MAX"}`} />
          <StatRow label="HP" value={`${character.hp} / ${character.max_hp}`} />
          <StatRow label="Zeny" value={formatZeny(character.zeny)} />
          <StatRow label="Map" value={character.current_map} />
        </div>
      </div>

      <Section title="Identity">
        <TextField label="Name" value={draft.name} onChange={set("name")} />
        <SelectField label="Class" value={draft.job} onChange={set("job")}
                     options={options.jobs.map((name) => ({ value: name, label: name }))} />
        <SelectField label="Map" value={draft.current_map_id} onChange={set("current_map_id")}
                     options={options.maps.map((map) => ({ value: map.id, label: map.name }))} />
      </Section>

      <Section title="Progress">
        <NumberField label="Level" min={1} max={99}
                     hint={draft.level === "" || draft.level === character.level
                       ? `each level is worth ${POINTS_PER_LEVEL} attribute points`
                       : pointsPreview(character, draft.level)}
                     value={draft.level} onChange={set("level")} />
        <NumberField label="Zeny" hint="whole number" value={draft.zeny}
                     onChange={(value) => set("zeny")(value === "" ? "" : Math.trunc(value))} />
      </Section>

      <Section title="Status">
        <NumberField label="HP" hint="capped at Max HP, which follows from level and VIT" value={draft.hp} onChange={set("hp")} />
        <NumberField label="Max SP" value={draft.max_sp} onChange={set("max_sp")} />
      </Section>

      <SaveBar dirty={dirty} saving={saving} onSave={save} onReset={() => setDraft(saved)} />
    </Window>
  );
}
