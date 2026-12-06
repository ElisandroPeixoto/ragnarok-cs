import { useEffect, useMemo, useState } from "react";
import Window, { EmptyState, Section } from "../components/Window.jsx";
import { BoxIcon } from "../components/Icons.jsx";
import { scrollToDetails } from "../components/scrollToDetails.js";
import { NumberField, SaveBar, SelectField, StatRow, TextField, changedFields } from "../components/Fields.jsx";
import { api, assetUrl } from "../api.js";

const EDITABLE = ["name", "type", "description", "drop_rate", "sell_price"];
const draftOf = (item) => Object.fromEntries(EDITABLE.map((key) => [key, item[key]]));
const SLOTS = 40;

// The same bag tabs as the game's inventory (backend/core/inventory_rules.py): Item, Misc and Card items have a tab
// each, every other type (equipment) goes to Equips.
const TABS = ["All", "Equips", "Item", "Misc", "Card"];
const tabOf = (item) => (["Item", "Misc", "Card"].includes(item.type) ? item.type : "Equips");
const SORTS = {
  default: { label: "Default order", compare: () => 0 },
  "name-asc": { label: "Name (A–Z)", compare: (a, b) => a.name.localeCompare(b.name) },
  "name-desc": { label: "Name (Z–A)", compare: (a, b) => b.name.localeCompare(a.name) },
  "rate-desc": { label: "Drop rate (high–low)", compare: (a, b) => b.drop_rate - a.drop_rate },
  "rate-asc": { label: "Drop rate (low–high)", compare: (a, b) => a.drop_rate - b.drop_rate },
  "price-desc": { label: "Sell price (high–low)", compare: (a, b) => (b.sell_price ?? 0) - (a.sell_price ?? 0) },
  "price-asc": { label: "Sell price (low–high)", compare: (a, b) => (a.sell_price ?? 0) - (b.sell_price ?? 0) },
  "drops-desc": { label: "Most dropped by", compare: (a, b) => b.dropped_by.length - a.dropped_by.length },
  type: { label: "Type", compare: (a, b) => a.type.localeCompare(b.type) || a.name.localeCompare(b.name) },
};   // the grid always shows at least a full bag, like the game's inventory

// Items: an inventory-like grid of icons; the details panel shows the collection picture and edits the item,
// including its default drop rate (what a new drop starts at; each monster keeps its own chance, set on the Monsters page)
export default function ItemsPage({ items, setItems, options, notify }) {
  const [query, setQuery] = useState("");
  const [tab, setTab] = useState("All");
  const [sort, setSort] = useState("default");
  const [selectedId, setSelectedId] = useState(items[0]?.id ?? null);
  const visible = useMemo(() => {
    const text = query.trim().toLowerCase();
    return items
      .filter((item) => (tab === "All" || tabOf(item) === tab) && (!text || item.name.toLowerCase().includes(text)))
      .sort(SORTS[sort].compare);   // filter returns a new array, so sorting it in place is safe
  }, [items, query, tab, sort]);
  const countOf = (name) => (name === "All" ? items.length : items.filter((item) => tabOf(item) === name).length);
  const selected = items.find((item) => item.id === selectedId) ?? null;
  const empty = Math.max(0, SLOTS - visible.length);

  return (
    <div className="page-grid">
      <Window icon={<BoxIcon />} title="Items" subtitle="Item catalogue and default drop rates"
              actions={<span className="counter">{items.length}</span>}>
        <div className="tabs">
          {TABS.map((name) => (
            <button key={name} type="button" className={`tab ${name === tab ? "active" : ""}`} onClick={() => setTab(name)}>
              {name} <span className="tab-count">{countOf(name)}</span>
            </button>
          ))}
        </div>
        <div className="filter-row">
          <div className="search">
            <input placeholder="Search items…" value={query} onChange={(event) => setQuery(event.target.value)} />
          </div>
          <select className="sort-select" value={sort} onChange={(event) => setSort(event.target.value)} aria-label="Sort items">
            {Object.entries(SORTS).map(([key, option]) => <option key={key} value={key}>{option.label}</option>)}
          </select>
        </div>
        <div className="slot-grid">
          {visible.map((item) => (
            <button key={item.id} type="button" title={`${item.name} (${item.drop_rate}%)`}
                    className={`slot ${item.id === selectedId ? "selected" : ""}`}
                    onClick={() => { setSelectedId(item.id); scrollToDetails(); }}>
              {item.icon ? <img className="pixel" src={assetUrl(item.icon)} alt={item.name} /> : <span>?</span>}
              <span className="slot-badge">{item.drop_rate}%</span>
            </button>
          ))}
          {Array.from({ length: empty }, (_, index) => <div key={`empty-${index}`} className="slot empty" />)}
        </div>
      </Window>

      {selected ? (
        <ItemDetails key={selected.id} item={selected} itemTypes={options.item_types} notify={notify}
                     onSaved={(saved) => setItems((list) => list.map((i) => (i.id === saved.id ? saved : i)))} />
      ) : (
        <Window title="Item Details"><EmptyState>Select an item.</EmptyState></Window>
      )}
    </div>
  );
}

function ItemDetails({ item, itemTypes, notify, onSaved }) {
  const [draft, setDraft] = useState(() => draftOf(item));
  const [saving, setSaving] = useState(false);
  useEffect(() => setDraft(draftOf(item)), [item]);

  const saved = draftOf(item);
  const changes = changedFields(saved, draft);
  const dirty = Object.keys(changes).length > 0;
  const set = (key) => (value) => setDraft((current) => ({ ...current, [key]: value }));

  async function save() {
    setSaving(true);
    try {
      const result = await api.updateItem(item.id, changes);
      onSaved(result);
      notify(`${result.name} saved.`);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Window id="details" className="details" icon={assetUrl(item.icon)} title="Item Details" subtitle={item.name}
            footer={<><span>Item ID {item.id}</span><span>RAGNAROK CHAOS SAGA</span></>}>
      <div className="details-hero">
        <div className="portrait collection">
          {item.collection ? <img className="pixel" src={assetUrl(item.collection)} alt="" /> : <span>no picture</span>}
        </div>
        <div className="hero-stats">
          <StatRow label="Type" value={item.type} />
          <StatRow label="Default drop rate" value={`${item.drop_rate}%`} />
          <StatRow label="Sell price" value={`${item.sell_price ?? 0}z`} />
          <StatRow label="Dropped by" value={item.dropped_by.length || "—"} />
        </div>
      </div>

      <Section>
        <p className="description">{item.description}</p>
      </Section>

      <Section title="Drop">
        <NumberField label="Default drop rate (%)" hint="Used when the item is added to a monster; cards use 1" min={0} max={100} step={0.1}
                     value={draft.drop_rate} onChange={set("drop_rate")} />
        {item.dropped_by.length > 0 ? (
          <div className="chips">
            {item.dropped_by.map((entry) => <span key={entry.monster} className="chip">{entry.monster} · {entry.drop_rate}%</span>)}
          </div>
        ) : (
          <p className="note">No monster drops this item. Add it to a monster on the Monsters page.</p>
        )}
      </Section>

      <Section title="Item">
        <NumberField label="Sell price" hint="What a merchant pays for one, in zeny" min={0} step={1} unit="z"
                     value={draft.sell_price ?? 0} onChange={(value) => set("sell_price")(value === "" ? 0 : value)} />
        <TextField label="Name" value={draft.name} onChange={set("name")} />
        <SelectField label="Type" value={draft.type} onChange={set("type")}
                     options={itemTypes.map((type) => ({ value: type, label: type }))} />
        <label className="field-block">
          <span className="field-label">Description</span>
          <textarea rows={3} value={draft.description} onChange={(event) => set("description")(event.target.value)} />
        </label>
      </Section>

      <SaveBar dirty={dirty} saving={saving} onSave={save} onReset={() => setDraft(saved)} />
    </Window>
  );
}
