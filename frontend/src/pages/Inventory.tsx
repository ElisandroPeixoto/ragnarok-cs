import { useCallback, useEffect, useRef, useState } from "react";
import { BookOpen, Backpack, Shield, Trash2 } from "lucide-react";
import { ApiError } from "../api/client";
import { characters, game, inventory } from "../api/endpoints";
import { GameLayout } from "../components/Layout";
import { JobSprite } from "../components/SheetSprite";
import { RequireCharacter } from "../components/RequireCharacter";
import { ItemIcon, Spinner, Window, ZenyAmount } from "../components/ui";
import { DestroyItemDialog, ItemDetailsDialog } from "../dialogs/ItemDialogs";
import { useSession } from "../state/session";
import type { GameConfig, InventoryEntry } from "../types";

// equipment slots around the sprite: (slot, label). The character faces the viewer, so the right hand is on the left
const EQUIP_LEFT = [["head", "Head"], ["armor", "Body"], ["right_hand", "R-Hand"], ["accessory_1", "Accessory"]];
const EQUIP_RIGHT = [["face", "Face"], ["garment", "Robe"], ["shoes", "Shoes"], ["left_hand", "L-Hand"], ["accessory_2", "Accessory"]];

interface Drag { slot: string; entry: InventoryEntry; x: number; y: number; started: boolean; startX: number; startY: number }

function InventoryContent() {
  const { character, update } = useSession();
  const [config, setConfig] = useState<GameConfig["inventory"] | null>(null);
  const [entries, setEntries] = useState<InventoryEntry[]>([]);
  const [error, setError] = useState("");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [tab, setTab] = useState(0);
  const [details, setDetails] = useState<InventoryEntry | null>(null);
  const [destroying, setDestroying] = useState<InventoryEntry | null>(null);
  const [drag, setDrag] = useState<Drag | null>(null);
  const dragRef = useRef<Drag | null>(null);
  const characterId = character!.id;

  const load = useCallback(async () => {
    try {
      setEntries(await inventory.list(characterId));
      setError("");
    } catch {
      setError("Could not load the inventory");
    }
  }, [characterId]);

  // what is worn changes the sprite and the status values: take the character again after a change
  const refresh = useCallback(() => characters.get(characterId).then(update).catch(() => {}), [characterId, update]);

  useEffect(() => {
    game.config().then((c) => setConfig(c.inventory)).catch(() => setError("Could not load the inventory"));
    load();
  }, [load]);

  /** The slot swap shows at once so the drop feels instant; the backend decides and its answer is the truth. */
  const drop = useCallback((from: string, to: string) => {
    if (from === to) return;
    setEntries((current) => current.map((entry) =>
      entry.slot === from ? { ...entry, slot: to } : entry.slot === to ? { ...entry, slot: from } : entry));
    inventory.move(characterId, from, to).then(setEntries).then(refresh).catch(load);
  }, [characterId, load, refresh]);

  // double click (or double tap): a worn item comes off, a piece of the Equips tab goes on; the backend picks where
  const toggleEquip = (entry: InventoryEntry) => {
    const worn = !entry.slot.startsWith("bag_");
    if (!worn && Number(entry.slot.slice(4)) >= config!.tab_size) return; // the other tabs are not equipment
    (worn ? inventory.unequip : inventory.equip)(characterId, entry.slot)
      .then((list) => { setEntries(list); setSelectedId(null); setError(""); return refresh(); })
      .catch((e) => setError(e instanceof ApiError ? e.detail : "Could not change the equipment"));
  };

  // custom drag (pointer events): works the same with a mouse and with a finger
  const onSlotDown = (event: React.PointerEvent, slot: string, entry: InventoryEntry) => {
    if (event.button !== 0) return;
    dragRef.current = { slot, entry, x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY, started: false };
  };
  useEffect(() => {
    const move = (event: PointerEvent) => {
      const current = dragRef.current;
      if (!current) return;
      const started = current.started || Math.hypot(event.clientX - current.startX, event.clientY - current.startY) > 6;
      dragRef.current = { ...current, x: event.clientX, y: event.clientY, started };
      if (started) setDrag(dragRef.current);
    };
    const up = (event: PointerEvent) => {
      const current = dragRef.current;
      dragRef.current = null;
      setDrag(null);
      if (!current) return;
      if (!current.started) return; // a click: handled by onClick
      const target = document.elementFromPoint(event.clientX, event.clientY)?.closest<HTMLElement>("[data-slot]");
      if (target?.dataset.slot) drop(current.slot, target.dataset.slot);
      suppressClick.current = true;
      setTimeout(() => { suppressClick.current = false; }, 0);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
    return () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
    };
  }, [drop]);
  const suppressClick = useRef(false);

  if (!config) return <GameLayout><Spinner /></GameLayout>;
  const bySlot = new Map(entries.map((entry) => [entry.slot, entry]));
  const selected = entries.find((entry) => entry.id === selectedId) ?? null;

  const renderSlot = (slot: string) => {
    const entry = bySlot.get(slot);
    const dragging = drag?.started && drag.slot === slot;
    return (
      <div key={slot} className={`slot-box ${entry && entry.id === selectedId ? "selected" : ""}`} data-slot={slot}>
        {entry && (
          <button className="item-tile" style={{ opacity: dragging ? 0.3 : 1 }}
                  title={entry.item.name + (entry.amount > 1 ? ` x${entry.amount}` : "")}
                  onPointerDown={(e) => onSlotDown(e, slot, entry)}
                  onClick={() => !suppressClick.current && setSelectedId(entry.id === selectedId ? null : entry.id)}
                  onDoubleClick={() => toggleEquip(entry)}
                  onContextMenu={(e) => { e.preventDefault(); setDetails(entry); }}>
            <ItemIcon icon={entry.item.icon} size={38} />
            {entry.amount > 1 && <span className="count">{entry.amount}</span>}
          </button>
        )}
      </div>
    );
  };

  const confirmDestroy = () => {
    const entry = destroying!;
    setDestroying(null);
    setEntries((current) => current.filter((other) => other.id !== entry.id));
    setSelectedId(null);
    inventory.destroy(characterId, entry.id).then(setEntries).then(refresh).catch(load);
  };

  const equipColumn = (slots: string[][]) => (
    <div className="equip-column">
      {slots.map(([slot, label]) => (
        <div key={slot} className="equip-slot">{renderSlot(slot)}<span>{label}</span></div>
      ))}
    </div>
  );

  return (
    <GameLayout>
      <div className="page-content">
        <h1 className="page-title left">Inventory</h1>
        {error && <p className="error-text">{error}</p>}
        <div className="inventory-grid">
          <Window title="Inventory" icon={Backpack} className="bag">
            <div className="tabs">
              {config.tabs.map((label, index) => (
                <button key={label} className={`tab ${index === tab ? "selected" : ""}`} onClick={() => setTab(index)}>{label}</button>
              ))}
            </div>
            <div className="bag-grid" style={{ gridTemplateColumns: `repeat(${config.columns}, var(--slot))` }}>
              {Array.from({ length: config.rows * config.columns }, (_, index) =>
                renderSlot(`bag_${tab * config.tab_size + index}`))}
            </div>
            <div className="bag-footer">
              <div>
                <button className="icon-btn" title="Details" aria-label="Details" onClick={() => selected && setDetails(selected)}><BookOpen size={22} /></button>
                <button className="icon-btn" title={selected?.item.permanent ? `${selected.item.name} cannot be destroyed` : "Destroy"}
                        aria-label="Destroy" disabled={selected?.item.permanent}
                        onClick={() => selected && setDestroying(selected)}><Trash2 size={22} /></button>
              </div>
              <ZenyAmount zeny={character!.zeny} />
            </div>
          </Window>
          <Window title="Equipment" icon={Shield} className="equipment" bodyClassName="equipment-body">
            {equipColumn(EQUIP_LEFT)}
            <div className="equip-sprite"><JobSprite sheet={character!.sheet} height={190} /></div>
            {equipColumn(EQUIP_RIGHT)}
          </Window>
        </div>
      </div>
      {drag?.started && (
        <div className="drag-ghost" style={{ left: drag.x, top: drag.y }}><ItemIcon icon={drag.entry.item.icon} size={38} /></div>
      )}
      {details && <ItemDetailsDialog item={details.item} amount={details.amount} onClose={() => setDetails(null)} />}
      {destroying && <DestroyItemDialog item={destroying.item} amount={destroying.amount} onConfirm={confirmDestroy}
                                        onCancel={() => setDestroying(null)} />}
    </GameLayout>
  );
}

export default function Inventory() {
  return <RequireCharacter><InventoryContent /></RequireCharacter>;
}
