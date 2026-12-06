import { Button, Dialog, ItemIcon } from "../components/ui";
import type { BattleResult, Drop } from "../types";

function Row({ label, value, color, small }: { label: string; value: string; color?: string; small?: boolean }) {
  return (
    <div className={`result-row ${small ? "small" : ""}`}>
      <span>{label}</span><strong style={{ color }}>{value}</strong>
    </div>
  );
}

function DropRow({ drop, lost }: { drop: Drop; lost?: boolean }) {
  return (
    <div className={`drop-row ${lost ? "lost" : ""}`}>
      <ItemIcon icon={drop.icon} size={24} /><span>{drop.name}</span><strong>x{drop.amount}</strong>
    </div>
  );
}

/** Pop up shown on the map after a battle (the backend worked out every number). */
export function BattleResultDialog({ result, onClose }: { result: BattleResult; onClose: () => void }) {
  const { victory } = result;
  return (
    <Dialog onClose={onClose}
            title={<span style={{ color: victory ? "var(--victory)" : "var(--defeat)", fontSize: 30 }}>
              {victory ? "Victory!" : "Defeat"}</span>}
            actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="result">
        <Row label="Total damage dealt" value={String(result.damage_dealt)} />
        <div className="indent">
          {result.monsters.map((monster, index) => <Row key={index} small label={monster.name} value={String(monster.damage)} />)}
        </div>
        <Row label="Damage received" value={String(result.damage_taken)} color="var(--damage)" />
        <hr />
        {victory ? (
          <>
            <Row label="EXP gained" value={`+${result.exp_gained}`} color="var(--victory)" />
            {result.level_up && <Row label="Level up" value={`Level ${result.level_up}`} color="var(--victory)" />}
            <hr />
            <div>Items</div>
            <div className="indent">
              {result.drops.length
                ? result.drops.map((drop) => <DropRow key={drop.item_id} drop={drop} />)
                : <span className="muted">No items dropped</span>}
            </div>
            {result.drops_lost.length > 0 && (
              <>
                <div style={{ color: "var(--damage)" }}>Bag full, left behind:</div>
                <div className="indent">{result.drops_lost.map((drop) => <DropRow key={drop.item_id} drop={drop} lost />)}</div>
              </>
            )}
          </>
        ) : <Row label="EXP lost" value={`-${result.exp_lost}`} color="var(--defeat)" />}
      </div>
    </Dialog>
  );
}
