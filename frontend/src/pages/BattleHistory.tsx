import { useEffect, useState } from "react";
import { History } from "lucide-react";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { Spinner, Window, ItemIcon } from "../components/ui";
import { useSession } from "../state/session";
import { LogRow } from "./battle/Panels";
import type { BattleRecord } from "../types";

const OUTCOME = {
  victory: { label: "Victory", color: "var(--victory)" },
  defeat: { label: "Defeat", color: "var(--defeat)" },
  left: { label: "Left", color: "var(--muted)" },
};

const when = (seconds: number) => new Date(seconds * 1000).toLocaleString(undefined, {
  day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
});

const minutes = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

function Row({ label, value, color }: { label: string; value: string | number; color?: string }) {
  return <div><dt>{label}</dt><dd style={{ color }}>{value}</dd></div>;
}

function BattleDetails({ battle }: { battle: BattleRecord }) {
  const { stats } = battle;
  const outcome = OUTCOME[battle.outcome];
  const killed = battle.monsters.filter((monster) => monster.killed).length;
  return (
    <Window title={<>{battle.map_name} <span style={{ color: outcome.color }}>· {outcome.label}</span></>}
            subtitle={<small className="muted">{when(battle.created_at)}</small>} bodyClassName="history-details">
      <div className="history-columns">
        <dl className="stat-list">
          <Row label="Duration" value={minutes(battle.duration)} />
          <Row label="Rounds" value={battle.rounds} />
          <Row label="Monsters defeated" value={`${killed} / ${battle.monsters.length}`} />
          <Row label="Damage dealt" value={battle.damage_dealt} />
          <Row label="Damage received" value={battle.damage_taken} color="var(--damage)" />
          <Row label="HP" value={`${battle.hp_start} → ${battle.hp_end}`} />
          {battle.outcome === "victory" && <Row label="EXP gained" value={`+${battle.exp_gained}`} color="var(--victory)" />}
          {battle.outcome === "defeat" && <Row label="EXP lost" value={`-${battle.exp_lost}`} color="var(--defeat)" />}
          {battle.level_up && <Row label="Level up" value={`Level ${battle.level_up}`} color="var(--victory)" />}
        </dl>
        <dl className="stat-list">
          <Row label="Your hits" value={`${stats.hero_hits} (${stats.hero_criticals} critical)`} />
          <Row label="Your misses" value={stats.hero_misses} />
          <Row label="Enemy hits" value={`${stats.monster_hits} (${stats.monster_criticals} critical)`} />
          <Row label="Enemy misses" value={stats.monster_misses} />
        </dl>
      </div>
      <h4 className="history-heading">Monsters</h4>
      <dl className="stat-list">
        {battle.monsters.map((monster, index) => (
          <Row key={index} label={`${monster.name}${monster.killed ? "" : " (alive)"}`} value={`${monster.damage} damage`} />
        ))}
      </dl>
      {battle.drops.length > 0 && (
        <>
          <h4 className="history-heading">Items</h4>
          <div className="history-drops">
            {battle.drops.map((drop, index) => (
              <span key={index} className="drop-row"><ItemIcon icon={drop.icon} size={24} />{drop.name} <strong>x{drop.amount}</strong></span>
            ))}
          </div>
        </>
      )}
      <h4 className="history-heading">Battle log</h4>
      <div className="log-feed history-log">
        {battle.log.map((entry, index) => <LogRow key={index} entry={entry} />)}
      </div>
    </Window>
  );
}

function HistoryContent() {
  const { character } = useSession();
  const [records, setRecords] = useState<BattleRecord[] | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!character) return;
    let current = true;
    characters.battles(character.id)
      .then((list) => { if (current) { setRecords(list); setSelectedId(list[0]?.id ?? null); } })
      .catch((e) => current && setError(e instanceof ApiError ? e.detail : "Could not load the history."));
    return () => { current = false; };
  }, [character?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const selected = records?.find((record) => record.id === selectedId) ?? null;
  return (
    <GameLayout>
      <div className="page-content">
        <div className="history-grid">
          <Window title="Battle History" icon={History} subtitle={<small className="muted">Your last 10 battles</small>}
                  bodyClassName="history-list">
            {error && <p className="error-text" role="alert">{error}</p>}
            {!records && !error && <Spinner />}
            {records?.length === 0 && <p className="muted">No battles yet. Hunt in a map to see them here.</p>}
            {records?.map((record) => {
              const outcome = OUTCOME[record.outcome];
              return (
                <button key={record.id} type="button" className={`history-item ${record.id === selectedId ? "selected" : ""}`}
                        aria-pressed={record.id === selectedId} onClick={() => setSelectedId(record.id)}>
                  <span className="history-outcome" style={{ color: outcome.color }}>{outcome.label}</span>
                  <span className="history-where"><strong>{record.map_name}</strong><small className="muted">{when(record.created_at)}</small></span>
                  <small className="muted history-summary">
                    {record.monsters.length} {record.monsters.length === 1 ? "monster" : "monsters"}
                    {record.outcome === "victory" && ` · +${record.exp_gained} EXP`}
                  </small>
                </button>
              );
            })}
          </Window>
          {selected ? <BattleDetails battle={selected} />
            : <Window title="Details"><p className="muted">Select a battle.</p></Window>}
        </div>
      </div>
    </GameLayout>
  );
}

export default function BattleHistory() {
  return <RequireCharacter><HistoryContent /></RequireCharacter>;
}
