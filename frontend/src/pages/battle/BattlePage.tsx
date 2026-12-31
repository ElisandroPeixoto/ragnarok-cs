import { skillOf, usableAp } from "../../lib/ap";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { Volume2, VolumeX } from "lucide-react";
import { battles, characters } from "../../api/endpoints";
import { GameLayout } from "../../components/Layout";
import { RequireCharacter } from "../../components/RequireCharacter";
import { Button, Centered, Spinner } from "../../components/ui";
import { useSession } from "../../state/session";
import { useSoundSwitch } from "../../lib/sound";
import type { BattleReply } from "../../types";
import { BattleBoard } from "./BattleBoard";
import { LogPanel, SKILL_KEYS, SkillsPanel, TurnPanel, UnitsPanel } from "./Panels";
import { useBattle } from "./useBattle";

function BattleScreen({ battleId, initial }: { battleId: string; initial: BattleReply | null }) {
  const navigate = useNavigate();
  const { character, update, setResult } = useSession();
  const [selected, setSelected] = useState<string | null>(null);
  const [mapId, setMapId] = useState(initial?.state.map_id ?? null);
  const [soundOn, toggleSound] = useSoundSwitch();

  // however the player leaves (Leave, the menu, Back), the character comes out with the HP the hunt left them
  const characterId = character?.id;
  useEffect(() => () => {
    if (characterId !== undefined) characters.get(characterId).then(update).catch(() => {});
  }, [characterId, update]);

  const leaveTo = useCallback((id: string | null) => navigate(id ? `/map/${id}` : "/profile", { replace: true }), [navigate]);

  // the hunt ended: the backend settles it from what happened in the battle; the map shows the result
  const finished = useCallback(async () => {
    try {
      const result = await battles.finish(battleId);
      update(result.character);
      setResult(result);
    } catch { /* already settled or gone: just go back */ }
    leaveTo(mapId);
  }, [battleId, leaveTo, mapId, setResult, update]);

  const { ui, model, error, move, attack, endTurn } = useBattle(battleId, initial, finished);
  useEffect(() => { if (ui) setMapId(ui.state.map_id); }, [ui?.state.map_id]); // eslint-disable-line react-hooks/exhaustive-deps

  const heroTurn = !!ui && !ui.winner && ui.units[ui.currentUnit]?.team === "player";
  const canAct = heroTurn && !ui!.locked;

  // whoever of the party is playing (between turns, the leader)
  const hero = ui ? (heroTurn ? ui.units[ui.currentUnit] : ui.units.hero) : null;
  useEffect(() => setSelected(null), [ui?.currentUnit]);

  const selectSkill = useCallback((name: string) => {
    if (!ui || !hero || !canAct || usableAp(hero, skillOf(ui.state, hero, name)) < skillOf(ui.state, hero, name).ap_cost) return;
    setSelected((current) => (current === name ? null : name));
  }, [ui, hero, canAct]);

  const onEndTurn = useCallback(() => { if (canAct) { setSelected(null); endTurn(); } }, [canAct, endTurn]);

  // Q W E R T then A S D F G select the hero's 1st..10th skill (pressing it again deselects), Space ends the turn
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey || !ui) return;
      if (event.target instanceof Element && event.target.closest("input, textarea")) return;
      if (event.code === "Space") { event.preventDefault(); onEndTurn(); return; }
      const index = SKILL_KEYS.indexOf(event.key.toUpperCase());
      const skills = hero?.skills ?? [];
      if (index >= 0 && index < skills.length) selectSkill(skills[index]);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [ui, hero, onEndTurn, selectSkill]);

  const leave = () => {
    if (ui?.winner) return; // the battle already ended and is going back to the map by itself
    battles.leave(battleId).catch(() => {});
    leaveTo(mapId);
  };

  const attackTiles = useMemo(() => (selected && canAct ? ui!.state.attack_tiles[selected] ?? [] : null), [selected, canAct, ui]);

  // area and self skills are cast by clicking any highlighted tile
  const target = selected && ui && hero ? skillOf(ui.state, hero, selected)?.target : undefined;
  const selfCast = target === "self" || target === "area" || target === "allies";
  const allyCast = target === "ally";

  const groundCast = target === "ground";

  if (error) return <Centered><p>{error}</p><Button onClick={() => leaveTo(mapId)}>Back</Button></Centered>;
  if (!ui) return <Centered><Spinner /></Centered>;

  return (
    <GameLayout className="battle">
      <div className="battle-grid">
        <div className="battle-board">
          <button type="button" className="sound-switch" onClick={toggleSound} aria-pressed={soundOn}
                  title={soundOn ? "Mute sounds" : "Turn sounds on"} aria-label={soundOn ? "Mute sounds" : "Turn sounds on"}>
            {soundOn ? <Volume2 size={16} /> : <VolumeX size={16} />}
          </button>
          <BattleBoard board={ui.state.board} background={ui.state.board.background_image} model={model} units={ui.units}
                       currentUnit={ui.currentUnit} reachable={canAct ? ui.state.reachable : {}} attackTiles={attackTiles} selfCast={selfCast} allyCast={allyCast} groundCast={groundCast}
                       canAct={canAct}
                       onTile={(col, row) => move(col, row)}
                       onEnemy={(id) => { const skill = selected; setSelected(null); if (skill) attack(id, skill); }} />
        </div>
        <UnitsPanel ui={ui} />
        <SkillsPanel ui={ui} selected={selected} enabled={canAct} onSelect={selectSkill} />
        <LogPanel entries={ui.log} />
        <TurnPanel ui={ui} canEnd={canAct} onEnd={onEndTurn} onLeave={leave} />
      </div>
    </GameLayout>
  );
}

export default function BattlePage() {
  const { battleId = "" } = useParams();
  const location = useLocation();
  const initial = (location.state as { reply?: BattleReply } | null)?.reply ?? null;
  return <RequireCharacter><BattleScreen key={battleId} battleId={battleId} initial={initial} /></RequireCharacter>;
}
