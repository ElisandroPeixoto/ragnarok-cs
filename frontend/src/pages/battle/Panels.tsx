import { useEffect, useRef, useState } from "react";
import { LogOut, Play, ScrollText, Timer, Zap } from "lucide-react";
import { HeadAvatar, MonsterSprite } from "../../components/SheetSprite";
import { Button } from "../../components/ui";
import { assetUrl } from "../../lib/format";
import { skillOf, usableAp } from "../../lib/ap";
import type { BattleUnit, LogEntry, Skill } from "../../types";
import type { Ui } from "./useBattle";

// Keyboard shortcuts: the hero's n-th skill is triggered by the n-th key
export const SKILL_KEYS = ["Q", "W", "E", "R", "T", "A", "S", "D", "F", "G"];

function PanelHeader({ icon: Icon, title, note }: { icon: typeof Zap; title: string; note?: React.ReactNode }) {
  return <div className="panel-header"><span><Icon size={16} />{title}</span>{note}</div>;
}

// ---------- units ----------
function UnitCard({ unit, active }: { unit: BattleUnit; active: boolean }) {
  return (
    <div className={`unit-card ${active ? "active" : ""} ${unit.hp > 0 ? "" : "dead"}`}>
      <div className="unit-top">
        <div className="unit-avatar">
          {unit.head ? <HeadAvatar head={unit.head} className="unit-face" /> : <MonsterSprite sheet={unit.sheet} width={46} height={46} />}
        </div>
        <div>
          <div className="unit-name">{unit.name}</div>
          {unit.job && <div className="unit-job">{unit.job}</div>}
          <div className="unit-pos">({unit.col}, {unit.row})</div>
        </div>
      </div>
      <div className="bar thin"><div className="bar-fill" style={{ width: `${unit.max_hp ? Math.max(0, unit.hp) / unit.max_hp * 100 : 0}%`, background: "var(--hp)" }} /></div>
      <div className="unit-stats"><span>HP: {unit.hp}/{unit.max_hp}</span><span className="ap-pill">AP: {unit.ap}{unit.bonus_ap ? <span className="bonus-ap"> +{unit.bonus_ap}</span> : null}/{unit.ap_cap ?? unit.max_ap}</span><span className="ap-pill mp-pill">MP: {unit.mp}/{unit.max_mp}</span></div>
      {unit.ap_cap ? (
        <div className="ap-bar" title={`${unit.ap} AP, plus ${unit.bonus_ap ?? 0} from ASPD (Basic Attack only), of ${unit.ap_cap}`}>
          {Array.from({ length: unit.ap_cap }, (_, slot) => (
            <span key={slot} className={slot < unit.ap ? "main" : slot < unit.ap + (unit.bonus_ap ?? 0) ? "bonus" : ""} />
          ))}
        </div>
      ) : null}
      {Object.keys(unit.effects ?? {}).length > 0 && (
        <div className="unit-effects">{Object.keys(unit.effects!).map((name) => <span key={name} className="ap-badge">{name}</span>)}</div>
      )}
      {unit.team === "player" && (
        <div className="bar thin" title="ASPD charge: when it fills, you get one blue AP">
          <div className="bar-fill" style={{ width: `${(unit.ap_charge ?? 0) * 2}%`, background: "var(--ap-bonus)" }} />
        </div>
      )}
    </div>
  );
}

export function UnitsPanel({ ui }: { ui: Ui }) {
  return (
    <div className="units-wrap">
      <div className="panel units-panel">
        {ui.turnOrder.filter((id) => ui.units[id]).map((id) => (
          <UnitCard key={id} unit={ui.units[id]} active={id === ui.currentUnit && !ui.winner} />
        ))}
      </div>
    </div>
  );
}

// ---------- skills ----------
/** The short word under a skill's name */
function skillKind(name: string, skill: Skill): string {
  if (name === "Heal" || name === "Detoxify") return "Heal";
  if (skill.damage > 0) return `Dmg ${skill.damage}%`;
  if (skill.target === "self" || skill.target === "ally" || skill.target === "allies") return "Buff";
  return name === "Steal" ? "Utility" : "Debuff";
}

export function SkillsPanel({ ui, selected, enabled, onSelect }: {
  ui: Ui; selected: string | null; enabled: boolean; onSelect: (name: string) => void;
}) {
  const current = ui.units[ui.currentUnit];
  const hero = current?.team === "player" ? current : ui.units.hero;
  const party = Object.values(ui.units).filter((unit) => unit.team === "player").length > 1;
  return (
    <div className="panel skills-panel">
      <PanelHeader icon={Zap} title={party ? `Skills · ${hero.name}` : "Skills"} note={<strong className="ap-note">AP: {hero.ap}{hero.bonus_ap ? <span className="bonus-ap"> +{hero.bonus_ap}</span> : null} · <span className="mp-text">MP: {hero.mp}</span></strong>} />
      <div className="skill-list">
        {hero.skills.map((name, index) => {
          const skill: Skill = skillOf(ui.state, hero, name);
          const usable = enabled && usableAp(hero, skill) >= skill.ap_cost;
          return (
            <button key={name} className={`skill-card ${selected === name ? "selected" : ""}`} disabled={!usable}
                    onClick={() => onSelect(name)}>
              <span className="skill-icon" style={{ backgroundImage: `url(${assetUrl(skill.icon)})` }}>{SKILL_KEYS[index]}</span>
              <span className="skill-info">
                <span className="skill-name">{name}</span>
                <span className="skill-meta"><small>{skill.level ? `Lv ${skill.level} · ` : ""}{skillKind(name, skill)}</small><span className="ap-badge">{skill.ap_cost} AP</span></span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ---------- log ----------
export function logMessage(entry: LogEntry): string {
  switch (entry.kind) {
    case "attack": return `${entry.actor} uses ${entry.skill} in ${entry.target}:`;
    case "skill": return `${entry.actor} uses ${entry.skill}${entry.target ? ` on ${entry.target}` : ""}`;
    case "move": return `${entry.actor} moves ${entry.tiles} ${entry.tiles === 1 ? "tile" : "tiles"} to (${entry.dest?.[0]}, ${entry.dest?.[1]})`;
    case "defeat": return `${entry.target} was defeated`;
    case "heal": return `${entry.actor}'s ${entry.skill} restores ${entry.amount} HP to ${entry.target}`;
    case "steal": return entry.item ? `${entry.actor} steals ${entry.item} from ${entry.target}`
      : `${entry.actor} fails to steal from ${entry.target}`;
    case "frozen": return `${entry.actor} is frozen and loses the turn`;
    case "exp": return `${entry.actor} gains ${entry.exp} EXP`;
    case "end": return entry.result === "victory" ? "Victory!" : "Defeat...";
  }
}

/** One line of the battle log (also used by the battle history). */
export function LogRow({ entry }: { entry: LogEntry }) {
  return (
    <div className="log-row">
      <small className="muted">R{String(entry.round).padStart(2, "0")}  </small>{logMessage(entry)}{" "}
      {entry.kind === "attack" && (entry.miss
        ? <span className="muted">miss</span>
        : <span style={{ color: "var(--damage)" }}>-{entry.damage} damage{entry.critical ? " (critical)" : ""}{entry.angle ? ` (${entry.angle} attack)` : ""}</span>)}
    </div>
  );
}

export function LogPanel({ entries }: { entries: LogEntry[] }) {
  const feed = useRef<HTMLDivElement>(null);
  // scroll only the log itself: scrollIntoView would also scroll the whole page at every new line
  useEffect(() => {
    const element = feed.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [entries.length]);
  return (
    <div className="panel log-panel">
      <PanelHeader icon={ScrollText} title="Battle Log" note={<small className="muted">Live Feed</small>} />
      <div className="log-feed" ref={feed}>
        {entries.map((entry, index) => <LogRow key={index} entry={entry} />)}
      </div>
    </div>
  );
}

// ---------- turn ----------
/** The "Time" box. It counts on its own (a timer here, not in the page) so the clock never re-renders the board. */
function TurnClock({ ui }: { ui: Ui }) {
  const [, setNow] = useState(0);
  useEffect(() => {
    if (ui.winner || ui.locked) return;
    const id = setInterval(() => setNow((n) => n + 1), 250);
    return () => clearInterval(id);
  }, [ui.winner, ui.locked]);
  let value: string;
  let color = "var(--text)";
  if (ui.winner === "victory") { value = "Victory!"; color = "var(--victory)"; }
  else if (ui.winner === "defeat") { value = "Defeat"; color = "var(--defeat)"; }
  else if (ui.units[ui.currentUnit]?.team === "enemy") { value = "Enemy"; color = "var(--defeat)"; }
  else {
    const seconds = Math.ceil((ui.deadline - performance.now()) / 1000);
    value = `${Math.max(0, Math.min(ui.state.turn_duration, seconds))}s`;
  }
  return <div className="stat-box"><small>Time</small><strong style={{ color }}>{value}</strong></div>;
}

export function TurnPanel({ ui, canEnd, onEnd, onLeave }: { ui: Ui; canEnd: boolean; onEnd: () => void; onLeave: () => void }) {
  return (
    <div className="panel turn-panel">
      <PanelHeader icon={Timer} title="Turn" />
      <div className="stat-boxes">
        <div className="stat-box"><small>Round</small><strong>{String(ui.round).padStart(2, "0")}</strong></div>
        <TurnClock ui={ui} />
      </div>
      <div className="turn-buttons">
        <Button kind="gold" disabled={!canEnd} onClick={onEnd} className="turn-end"><Play size={20} />Turn End</Button>
        <button className="leave" title="Leave" aria-label="Leave" onClick={onLeave}><LogOut size={22} /></button>
      </div>
    </div>
  );
}
