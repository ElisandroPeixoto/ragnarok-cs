import { useEffect, useState } from "react";
import Window, { EmptyState, Section } from "../components/Window.jsx";
import { MapIcon } from "../components/Icons.jsx";
import { scrollToDetails } from "../components/scrollToDetails.js";
import { NumberField, SaveBar, SelectField, TextField, changedFields } from "../components/Fields.jsx";
import { api, assetUrl } from "../api.js";

const EDITABLE = ["name", "level_range", "zone", "about", "town_image", "background_image"];
const draftOf = (map) => Object.fromEntries(EDITABLE.map((key) => [key, map[key] ?? ""]));
const routeDraftOf = (route) => ({ direction: route.direction ?? "", travel_seconds: route.travel_seconds, x: route.x, y: route.y });

// Maps: names, images and the routes (exits) of each map. A route's travel time is how many seconds the character
// walks before the new map opens; 0 makes the access instant.
export default function MapsPage({ maps, setMaps, options, notify }) {
  const [selectedId, setSelectedId] = useState(maps[0]?.id ?? null);
  const selected = maps.find((map) => map.id === selectedId) ?? null;

  return (
    <div className="page-grid">
      <Window icon={<MapIcon />} title="Maps" subtitle="Names, images and routes"
              actions={<span className="counter">{maps.length}</span>}>
        <div className="card-grid">
          {maps.map((map) => (
            <button key={map.id} type="button" className={`card ${map.id === selectedId ? "selected" : ""}`}
                    onClick={() => { setSelectedId(map.id); scrollToDetails(); }}>
              {map.town_image ? <img className="map-thumb" src={assetUrl(map.town_image)} alt="" /> : <div className="map-thumb" />}
              <strong>{map.name}</strong>
              <span className="muted">{map.routes.length} routes</span>
            </button>
          ))}
        </div>
        <p className="note">New maps are added in seed_data.py; here you edit the ones that exist.</p>
      </Window>

      {selected ? (
        <MapDetails key={selected.id} map={selected} options={options} notify={notify}
                    onSaved={(saved) => setMaps((list) => list.map((m) => (m.id === saved.id ? saved : m)))} />
      ) : (
        <Window title="Map Details"><EmptyState>Select a map.</EmptyState></Window>
      )}
    </div>
  );
}

function MapDetails({ map, options, notify, onSaved }) {
  const [draft, setDraft] = useState(() => draftOf(map));
  const [saving, setSaving] = useState(false);
  useEffect(() => setDraft(draftOf(map)), [map]);

  const saved = draftOf(map);
  const changes = changedFields(saved, draft);
  const dirty = Object.keys(changes).length > 0;
  const set = (key) => (value) => setDraft((current) => ({ ...current, [key]: value }));
  const imageOptions = (paths) => [{ value: "", label: "(none)" }, ...paths.map((path) => ({ value: path, label: path }))];

  async function save() {
    setSaving(true);
    try {
      const result = await api.updateMap(map.id, changes);
      onSaved(result);
      notify(`${result.name} saved.`);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Window id="details" className="details" icon={<MapIcon />} title="Map Details" subtitle={map.name}
            footer={<><span>Map ID {map.id}</span><span>RAGNAROK CHAOS SAGA</span></>}>
      <Section title="Map">
        <TextField label="Name" value={draft.name} onChange={set("name")} />
        <TextField label="Level range" hint='e.g. "1 - 10"' value={draft.level_range} onChange={set("level_range")} />
        <SelectField label="Zone" value={draft.zone} onChange={set("zone")}
                     options={options.zones.map((zone) => ({ value: zone, label: zone }))} />
        <label className="field-block">
          <span className="field-label">About</span>
          <textarea rows={3} value={draft.about} onChange={(event) => set("about")(event.target.value)} />
        </label>
      </Section>

      <Section title="Images">
        <SelectField label="Town map" hint="the picture with the markers" value={draft.town_image}
                     onChange={set("town_image")} options={imageOptions(options.map_images)} />
        <SelectField label="Background" hint="faded picture behind the screen" value={draft.background_image}
                     onChange={set("background_image")} options={imageOptions(options.background_images)} />
        <div className="map-preview">
          <div><small>Town map</small>{draft.town_image ? <img className="map-thumb" src={assetUrl(draft.town_image)} alt="" /> : <div className="map-thumb" />}</div>
          <div><small>Background</small>{draft.background_image ? <img className="map-thumb" src={assetUrl(draft.background_image)} alt="" /> : <div className="map-thumb" />}</div>
        </div>
      </Section>

      <SaveBar dirty={dirty} saving={saving} onSave={save} onReset={() => setDraft(saved)} />

      <Section title="Routes">
        {map.routes.length === 0 && <p className="note">This map has no routes.</p>}
        <ul className="route-list">
          {map.routes.map((route) => (
            <RouteEditor key={route.id} mapId={map.id} route={route} notify={notify}
                         onSaved={(saved) => onSaved({ ...map, routes: map.routes.map((r) => (r.id === saved.id ? saved : r)) })} />
          ))}
        </ul>
        <p className="note">Travel time is the walk before the new map opens, in seconds; 0 makes the access instant.</p>
      </Section>

      {map.monsters.length > 0 && (
        <Section title="Monsters">
          <div className="chips">
            {map.monsters.map((monster) => <span key={monster.name} className="chip">{monster.name} · {monster.spawn_rate}%</span>)}
          </div>
        </Section>
      )}
    </Window>
  );
}

// One route: its own save button, since routes are saved apart from the map's fields
function RouteEditor({ mapId, route, notify, onSaved }) {
  const [draft, setDraft] = useState(() => routeDraftOf(route));
  const [saving, setSaving] = useState(false);
  useEffect(() => setDraft(routeDraftOf(route)), [route]);

  const saved = routeDraftOf(route);
  const changes = changedFields(saved, draft);
  const dirty = Object.keys(changes).length > 0;
  const set = (key) => (value) => setDraft((current) => ({ ...current, [key]: value }));

  async function save() {
    setSaving(true);
    try {
      onSaved(await api.updateRoute(mapId, route.id, changes));
      notify(`Route to ${route.target_name ?? route.name} saved.`);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <li>
      <strong>To {route.target_name ?? route.name}</strong>
      <NumberField label="Travel time (s)" hint="0 = instant" min={0} max={600} value={draft.travel_seconds}
                   onChange={set("travel_seconds")} />
      <TextField label="Direction" value={draft.direction} onChange={set("direction")} />
      <NumberField label="Marker X" hint="0 to 1 across the town map" min={0} max={1} step={0.01} value={draft.x} onChange={set("x")} />
      <NumberField label="Marker Y" hint="0 to 1 down the town map" min={0} max={1} step={0.01} value={draft.y} onChange={set("y")} />
      <SaveBar dirty={dirty} saving={saving} onSave={save} onReset={() => setDraft(saved)} />
    </li>
  );
}
