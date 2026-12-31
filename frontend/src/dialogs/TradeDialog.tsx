import { useEffect, useState } from "react";
import { inventory } from "../api/endpoints";
import { ApiError } from "../api/client";
import { Button, Dialog, ItemIcon, Spinner } from "../components/ui";
import { formatZeny } from "../lib/format";
import type { Character, InventoryEntry, Npc } from "../types";

/** Pop up where the player sells bag items to a vendor. Pick an item (click, tap or drag it to the right); a pile asks
 *  how many. The total is shown at once, but nothing is sold until OK, and the backend checks and prices every line. */
export function TradeDialog({ vendor, character, onClose, onSold }: {
  vendor: Npc; character: Character; onClose: () => void; onSold: (character: Character) => void;
}) {
  const [bag, setBag] = useState<InventoryEntry[] | null>(null);
  const [sale, setSale] = useState<Record<number, number>>({});
  const [asking, setAsking] = useState<number | null>(null);
  const [quantity, setQuantity] = useState("1");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [finished, setFinished] = useState<{ quest: string; character: Character } | null>(null);

  useEffect(() => {
    inventory.list(character.id)
      .then((entries) => setBag(entries.filter((entry) => entry.slot.startsWith("bag_") && !entry.item.permanent)))
      .catch(() => setError("Could not load your items."));
  }, [character.id]);

  const entryOf = (id: number) => bag?.find((entry) => entry.id === id);
  const left = (id: number) => (entryOf(id)?.amount ?? 0) - (sale[id] ?? 0);
  const total = Object.entries(sale).reduce((sum, [id, amount]) => sum + (entryOf(Number(id))?.item.sell_price ?? 0) * amount, 0);

  const add = (id: number, amount: number) => {
    setSale((current) => ({ ...current, [id]: (current[id] ?? 0) + amount }));
    setError("");
  };
  const pick = (id: number) => {
    if (left(id) <= 0) return;
    if (left(id) === 1) return add(id, 1);
    setAsking(id);
    setQuantity("1");
    setError("");
  };
  const confirmQuantity = () => {
    const amount = parseInt(quantity, 10);
    const maximum = asking === null ? 0 : left(asking);
    if (!(amount >= 1 && amount <= maximum)) return setError(`Type a number from 1 to ${maximum}`);
    add(asking!, amount);
    setAsking(null);
  };

  const confirmSale = async () => {
    if (busy || !Object.keys(sale).length) return;
    setBusy(true);
    try {
      const result = await inventory.sell(character.id, Object.entries(sale).map(([id, amount]) => ({ entry_id: Number(id), amount })));
      if (result.completed) setFinished({ quest: result.completed, character: result.character });
      else onSold(result.character);
    } catch (e) {
      setBusy(false);
      setError(e instanceof ApiError ? e.detail : "Could not sell.");
    }
  };

  if (finished) {
    const close = () => onSold(finished.character);
    return (
      <Dialog title="Quest completed" onClose={close} actions={<Button onClick={close}>OK</Button>}>
        <p><strong>{finished.quest}</strong> is done, and the zeny is yours. Go and see the <strong>Hostess</strong>.</p>
      </Dialog>
    );
  }

  const lines = Object.keys(sale).map(Number);
  return (
    <Dialog title={`${vendor.name} - Sell`} onClose={onClose} wide
            actions={<>
              <Button kind="secondary" onClick={onClose}>CANCEL</Button>
              <Button disabled={!lines.length || asking !== null || busy} onClick={confirmSale}>OK</Button>
            </>}>
      {!bag ? <Spinner /> : (
        <div className="trade">
          <div className="trade-col">
            <div className="trade-head"><strong>Your items</strong><span style={{ color: "var(--gold-text)" }}>Zeny: {formatZeny(character.zeny)}</span></div>
            <div className="trade-bag">
              {bag.filter((entry) => left(entry.id) > 0).map((entry) => (
                <button key={entry.id} className="trade-tile" draggable
                        onDragStart={(e) => e.dataTransfer.setData("text/plain", String(entry.id))}
                        onClick={() => pick(entry.id)}
                        title={`${entry.item.name} - ${formatZeny(entry.item.sell_price)} each`}>
                  <ItemIcon icon={entry.item.icon} size={36} />
                  {left(entry.id) > 1 && <span className="count">{left(entry.id)}</span>}
                </button>
              ))}
              {!bag.some((entry) => left(entry.id) > 0) && <span className="muted">Nothing left to sell</span>}
            </div>
          </div>
          <div className="trade-col">
            <strong>{vendor.name} receives</strong>
            <div className="trade-sale" onDragOver={(e) => e.preventDefault()}
                 onDrop={(e) => { e.preventDefault(); pick(Number(e.dataTransfer.getData("text/plain"))); }}>
              {lines.length ? lines.map((id) => {
                const entry = entryOf(id)!;
                return (
                  <div key={id} className="sale-line">
                    <ItemIcon icon={entry.item.icon} size={28} />
                    <div className="grow"><strong>{entry.item.name} x{sale[id]}</strong><small>{formatZeny(entry.item.sell_price)} each</small></div>
                    <strong style={{ color: "var(--gold-text)" }}>{formatZeny(entry.item.sell_price * sale[id])}</strong>
                    <button className="icon-btn" aria-label="Remove" onClick={() => setSale(({ [id]: _, ...rest }) => rest)}>×</button>
                  </div>
                );
              }) : <span className="muted">Drag items here, or tap them, to sell</span>}
            </div>
            <div className="trade-total"><strong>Total</strong><strong style={{ color: "var(--gold-text)", fontSize: 18 }}>{formatZeny(total)}</strong></div>
            {error && asking === null && <p className="error-text">{error}</p>}
          </div>
          {asking !== null && (
            <div className="quantity-overlay">
              <div className="quantity-card">
                <strong>{entryOf(asking)?.item.name}</strong>
                <span>How many? (you have {left(asking)})</span>
                <div className="row">
                  <input value={quantity} inputMode="numeric" autoFocus
                         onChange={(e) => setQuantity(e.target.value.replace(/\D/g, ""))}
                         onKeyDown={(e) => e.key === "Enter" && confirmQuantity()} />
                  <Button kind="secondary" onClick={() => setQuantity(String(left(asking)))}>MAX</Button>
                </div>
                {error && <p className="error-text">{error}</p>}
                <div className="row">
                  <Button kind="secondary" onClick={() => { setAsking(null); setError(""); }}>CANCEL</Button>
                  <Button onClick={confirmQuantity}>OK</Button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </Dialog>
  );
}
