import { Button, Dialog, ItemIcon } from "../components/ui";
import { assetUrl, formatZeny } from "../lib/format";
import type { Item } from "../types";

/** An item's details: the collection picture, name, type and description. */
export function ItemDetailsDialog({ item, amount, onClose }: { item: Item; amount: number; onClose: () => void }) {
  return (
    <Dialog onClose={onClose} actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="item-details">
        <div className="collection">
          {item.collection && <img className="pixel" src={assetUrl(item.collection)} alt="" />}
        </div>
        <div className="grow">
          <h3>{item.name}</h3>
          <div className="muted">Type: {item.type}</div>
          {item.job && <div className="muted">Only for: {item.job}</div>}
          <div className="muted">Sell price: {formatZeny(item.sell_price)}</div>
          {amount > 1 && <div className="muted">Amount: {amount}</div>}
          <hr />
          <p>{item.description}</p>
          {item.bonus.length > 0 && (
            <div className="item-bonus">
              <strong>Bonus</strong>
              {item.bonus.map((line) => <div key={line}>{line}</div>)}
            </div>
          )}
        </div>
      </div>
    </Dialog>
  );
}

/** Asks before destroying an inventory item (the whole pile). */
export function DestroyItemDialog({ item, amount, onConfirm, onCancel }: {
  item: Item; amount: number; onConfirm: () => void; onCancel: () => void;
}) {
  const what = amount > 1 ? `${item.name} x${amount}` : item.name;
  return (
    <Dialog title="Destroy item" onClose={onCancel}
            actions={<>
              <Button kind="secondary" onClick={onCancel}>CANCEL</Button>
              <Button kind="alert" onClick={onConfirm}>DESTROY</Button>
            </>}>
      <div className="row" style={{ alignItems: "center" }}>
        <ItemIcon icon={item.icon} size={38} />
        <span>Are you sure you want to destroy {what}? This cannot be undone.</span>
      </div>
    </Dialog>
  );
}
