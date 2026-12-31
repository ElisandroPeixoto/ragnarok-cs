import { useEffect, useState } from "react";
import Window, { EmptyState, Section } from "../components/Window.jsx";
import { MonsterIcon } from "../components/Icons.jsx";
import { scrollToDetails } from "../components/scrollToDetails.js";
import SpritePreview, { defaultClip } from "../components/SpritePreview.jsx";
import { NumberField, SaveBar, SelectField, changedFields } from "../components/Fields.jsx";
import { api, assetUrl } from "../api.js";

// combat values of the monster, in the order of the character's Status card in the game
const STATS = [
  { key: "hp_regen", label: "HP Regen", hint: "not used in battle yet" },
  { key: "aspd", label: "ASPD", hint: "every 50 charged = +1 AP" },
  { key: "attack", label: "Attack", hint: "before the target's defense" },
  { key: "long_range_attack", label: "Long Range Attack", hint: "not used in battle yet" },
  { key: "magic_attack", label: "Magic Attack", hint: "not used in battle yet" },
  { key: "defense", label: "Defense", hint: "100 halves the damage taken" },
  { key: "magic_defense", label: "Magic Defense", hint: "not used in battle yet" },
  { key: "cast_reduction", label: "Cast Time reduction", hint: "not used in battle yet", max: 100, unit: "%" },
  { key: "critical", label: "Critical Chance", max: 100, step: 0.1, unit: "%" },
  { key: "hit", label: "Hit", hint: "against the target's Flee" },
  { key: "flee", label: "Flee", hint: "against the attacker's Hit" },
];
const EDITABLE = ["sheet", "ai", "level", "base_exp", "max_hp", "max_ap", "max_mp", ...STATS.map((stat) => stat.key), "drops"];
const draftOf = (monster) => Object.fromEntries(EDITABLE.map((key) => [key, monster[key]]));

// Monsters: a grid of animated slots; the details panel edits the sheet, the combat mode, the stats and the drops
export default function MonstersPage({ monsters, setMonsters, items, setItems, options, sheets, notify }) {
  const [selectedId, setSelectedId] = useState(monsters[0]?.id ?? null);
  const selected = monsters.find((monster) => monster.id === selectedId) ?? null;
  const aiLabel = (id) => options.ai_modes.find((mode) => mode.id === id)?.label ?? id;

  return (
    <div className="page-grid">
      <Window icon={<MonsterIcon />} title="Monsters" subtitle="Battle data, combat mode and drops"
              actions={<span className="counter">{monsters.length}</span>}>
        <div className="card-grid">
          {monsters.map((monster) => (
            <button key={monster.id} type="button"
                    className={`card ${monster.id === selectedId ? "selected" : ""}`}
                    onClick={() => { setSelectedId(monster.id); scrollToDetails(); }}>
              <div className="card-sprite">
                <SpritePreview sheet={sheets[`monsters/${monster.sheet}`]} clip="idle_sw" />
              </div>
              <strong>{monster.name}</strong>
              <span className="muted">Lv {monster.level} · {aiLabel(monster.ai)}</span>
              <span className="tag">{monster.drops.length} drops</span>
            </button>
          ))}
        </div>
      </Window>

      {selected ? (
        <MonsterDetails key={selected.id} monster={selected} items={items} options={options} sheets={sheets}
                        notify={notify}
                        onSaved={(saved) => {
                          setMonsters((list) => list.map((m) => (m.id === saved.id ? saved : m)));
                          // "dropped by" on the items page follows the new drop list
                          api.items().then(setItems).catch(() => {});
                        }} />
      ) : (
        <Window title="Monster Details"><EmptyState>Select a monster.</EmptyState></Window>
      )}
    </div>
  );
}

function MonsterDetails({ monster, items, options, sheets, notify, onSaved }) {
  const [draft, setDraft] = useState(() => draftOf(monster));
  const [saving, setSaving] = useState(false);
  const [clip, setClip] = useState(null);
  const [newDrop, setNewDrop] = useState("");
  useEffect(() => setDraft(draftOf(monster)), [monster]);

  const saved = draftOf(monster);
  const changes = changedFields(saved, draft);
  const dirty = Object.keys(changes).length > 0;
  const set = (key) => (value) => setDraft((current) => ({ ...current, [key]: value }));
  const sheet = sheets[`monsters/${draft.sheet}`];
  const shownClip = clip && sheet?.clips?.[clip] ? clip : defaultClip(sheet);
  const mode = options.ai_modes.find((entry) => entry.id === draft.ai);
  const itemById = Object.fromEntries(items.map((item) => [item.id, item]));
  const addable = items.filter((item) => !draft.drops.some((drop) => drop.item_id === item.id));

  async function save() {
    setSaving(true);
    try {
      const result = await api.updateMonster(monster.id, changes);
      onSaved(result);
      notify(`${result.name} saved.`);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  function addDrop() {
    const item = addable.find((entry) => entry.id === newDrop) ?? addable[0];
    // a new drop starts at the item's default rate
    if (item) set("drops")([...draft.drops, { item_id: item.id, drop_rate: item.drop_rate }]
      .sort((a, b) => a.item_id.localeCompare(b.item_id)));
    setNewDrop("");
  }

  return (
    <Window id="details" className="details" title="Monster Details" subtitle={monster.name}
            footer={<><span>Monster ID {monster.id}</span><span>RAGNAROK CHAOS SAGA</span></>}>
      <div className="details-hero">
        <div className="portrait large">
          <SpritePreview sheet={sheet} clip={shownClip} scale={1.6} />
        </div>
        <div className="hero-stats">
          <SelectField label="Sprite sheet" value={draft.sheet} onChange={(value) => { set("sheet")(value); setClip(null); }}
                       options={options.sheets.monsters.map((name) => ({ value: name, label: name }))} />
          <SelectField label="Preview" value={shownClip ?? ""} onChange={setClip}
                       options={Object.keys(sheet?.clips ?? {}).map((name) => ({ value: name, label: name }))} />
        </div>
      </div>

      <Section title="Combat mode">
        <div className="mode-list">
          {options.ai_modes.map((entry) => (
            <label key={entry.id} className={`mode ${draft.ai === entry.id ? "active" : ""}`}>
              <input type="radio" name="ai" value={entry.id} checked={draft.ai === entry.id}
                     onChange={() => set("ai")(entry.id)} />
              <span>
                <strong>{entry.label}</strong>
                <small>{entry.description}</small>
              </span>
            </label>
          ))}
        </div>
        {!mode && <p className="note warning">Unknown mode "{draft.ai}": pick one of the list.</p>}
      </Section>

      <Section title="Stats">
        <NumberField label="Level" min={1} value={draft.level} onChange={set("level")} />
        <NumberField label="Base EXP" hint="EXP for a kill at a similar level" value={draft.base_exp} onChange={set("base_exp")} />
        <NumberField label="Max HP" hint="a monster starts the hunt with all of it" min={1} value={draft.max_hp} onChange={set("max_hp")} />
        <NumberField label="Max AP" value={draft.max_ap} onChange={set("max_ap")} />
        <NumberField label="Max MP" value={draft.max_mp} onChange={set("max_mp")} />
        {STATS.map(({ key, ...field }) => (
          <NumberField key={key} {...field} value={draft[key]} onChange={set(key)} />
        ))}
      </Section>

      <Section title="Drops">
        {draft.drops.length === 0 && <p className="note">This monster drops nothing.</p>}
        <ul className="drop-list">
          {draft.drops.map((drop) => {
            const item = itemById[drop.item_id];
            const setRate = (rate) => set("drops")(draft.drops.map((entry) =>
              (entry.item_id === drop.item_id ? { ...entry, drop_rate: rate } : entry)));
            return (
              <li key={drop.item_id}>
                {item?.icon && <img className="pixel" src={assetUrl(item.icon)} alt="" />}
                <span className="drop-name">{item?.name ?? drop.item_id}</span>
                <input className="rate-input" type="number" min={0} max={100} step={0.1} value={drop.drop_rate ?? ""}
                       title="Chance (%) this monster drops the item"
                       onChange={(event) => setRate(event.target.value === "" ? "" : Number(event.target.value))} />
                <span className="rate-unit">%</span>
                <button type="button" className="icon-button" title="Remove drop"
                        onClick={() => set("drops")(draft.drops.filter((entry) => entry.item_id !== drop.item_id))}>×</button>
              </li>
            );
          })}
        </ul>
        {addable.length > 0 && (
          <div className="add-row">
            <select value={newDrop || addable[0].id} onChange={(event) => setNewDrop(event.target.value)}>
              {addable.map((item) => <option key={item.id} value={item.id}>{item.name} (default {item.drop_rate}%)</option>)}
            </select>
            <button type="button" className="button" onClick={addDrop}>Add drop</button>
          </div>
        )}
        <p className="note">Each monster has its own chance for an item (0 to 100%): the same item can be rare for one monster and common for another. A new drop starts at the item's default rate (Items page).</p>
      </Section>

      <SaveBar dirty={dirty} saving={saving} onSave={save} onReset={() => setDraft(saved)} />
    </Window>
  );
}
