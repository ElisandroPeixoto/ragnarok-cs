import { MonsterSprite } from "../components/SheetSprite";
import { Button, Dialog } from "../components/ui";
import type { MapMonster } from "../types";

// the names of the combat modes (AI_MODES in backend/api/v1/endpoints/admin.py)
const BEHAVIOUR: Record<string, string> = {
  passive: "Passive",
  attack_every_turn: "Attack only",
  approach_and_attack: "Approach and attack",
  move_and_attack: "Move and attack",
};

/** A monster's numbers: HP, base AP, attack, defense... (the same values the battle uses). */
export function MonsterDetailsDialog({ monster, onClose }: { monster: MapMonster; onClose: () => void }) {
  const d = monster.details;
  const rows: [string, string | number][] = [
    ["Max HP", d.max_hp], ["Base AP", d.base_ap], ["MP", d.base_mp], ["ASPD", d.aspd], ["HP Regen", `${d.hp_regen} / 5s`],
    ["Attack", d.attack], ["Long Range Attack", d.long_range_attack], ["Magic Attack", d.magic_attack],
    ["Defense", d.defense], ["Magic Defense", d.magic_defense], ["Cast Time", `-${d.cast_reduction}%`],
    ["Critical Chance", `${d.critical}%`], ["Hit", d.hit], ["Flee", d.flee],
  ];
  return (
    <Dialog onClose={onClose} title={monster.name} actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="monster-details-body">
        <div className="monster-details-head">
          <MonsterSprite sheet={monster.sheet} width={90} height={90} />
          <div>
            <div>Level {monster.level}</div>
            <div className="muted">Base EXP: {monster.base_exp}</div>
            <div className="muted">Behaviour: {BEHAVIOUR[d.ai] ?? d.ai}</div>
          </div>
        </div>
        <dl className="stat-list">
          {rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
      </div>
    </Dialog>
  );
}
