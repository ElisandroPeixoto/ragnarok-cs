import { useCallback, useEffect, useRef, useState } from "react";
import { battles } from "../../api/endpoints";
import { ApiError } from "../../api/client";
import { loadSheet, rememberSheets } from "../../lib/sheets";
import { playSound, playWeaponSound } from "../../lib/sound";
import { playSkillSound, preloadSkillEffects, skillEffect, skillId } from "../../lib/skillEffects";
import type { BattleEvent, BattleReply, BattleState, BattleUnit, LogEntry } from "../../types";
import { headHeight, play, startWalk, visualUnit, walkSeconds, POPUP_DELAY, WALK_SECONDS_PER_TILE, type BattleModel } from "./model";

const ENEMY_ACTION_DELAY = 700; // ms between the monsters' actions (so the player can follow them); mirrors the backend's turn budget
const END_DELAY = 2000; // ms between the last hit and going back to the map

export interface Ui {
  state: BattleState;
  units: Record<string, BattleUnit>;
  turnOrder: string[];
  currentUnit: string;
  round: number;
  winner: BattleState["winner"];
  log: LogEntry[];
  /** true while a request or the playback of its events is running: the player cannot act */
  locked: boolean;
  /** performance.now() time the hero's clock reaches zero */
  deadline: number;
}

const sleep = (ms: number) => (ms > 0 ? new Promise<void>((resolve) => setTimeout(resolve, ms)) : Promise.resolve());

function toUi(state: BattleState, locked: boolean, received: number): Ui {
  return {
    state, units: state.units, turnOrder: state.turn_order, currentUnit: state.current_unit, round: state.round,
    winner: state.winner, log: state.log, locked, deadline: received + state.time_left * 1000,
  };
}

/** Owns a battle: shows what the backend sends, sends the hero's actions and plays back the events each answer
 *  carries (walks, hits, the monsters' turns). It has no rules of its own. */
export function useBattle(battleId: string, initial: BattleReply | null, onFinished: () => void) {
  const model = useRef<BattleModel>({ units: {}, popups: [], effects: [], walls: [], sheets: {} });
  const [ui, setUi] = useState<Ui | null>(null);
  const [error, setError] = useState("");
  const closed = useRef(false);
  const popupId = useRef(0);
  const finishing = useRef(false);

  const syncModel = useCallback((state: BattleState) => {
    const units = model.current.units;
    for (const [id, unit] of Object.entries(state.units)) {
      if (!units[id]) units[id] = visualUnit(id, unit);
    }
    for (const id of Object.keys(units)) if (!state.units[id]) delete units[id];
    model.current.sheets = { ...model.current.sheets, ...state.sheets };
    model.current.walls = state.walls;
    // the state only brings plain sheets: the hero's (body + head) is put together here
    for (const unit of Object.values(state.units)) {
      if (model.current.sheets[unit.sheet]) continue;
      loadSheet(unit.sheet).then((sheet) => { if (sheet) model.current.sheets[unit.sheet] = sheet; });
    }
  }, []);

  const begin = useCallback((state: BattleState) => {
    rememberSheets(state.sheets);
    preloadSkillEffects(Object.values(state.units).filter((unit) => unit.team === "player").flatMap((unit) => unit.skills));
    syncModel(state);
    setUi(toUi(state, false, performance.now()));
  }, [syncModel]);

  // opening: the Hunt button hands over the first state; a reload asks the backend for it
  useEffect(() => {
    closed.current = false;
    if (initial) begin(initial.state);
    else battles.get(battleId).then(begin).catch(() => setError("This battle is over."));
    return () => { closed.current = true; };
  }, [battleId]); // eslint-disable-line react-hooks/exhaustive-deps

  const patchUnit = (id: string, patch: Partial<BattleUnit>) =>
    setUi((current) => current && current.units[id]
      ? { ...current, units: { ...current.units, [id]: { ...current.units[id], ...patch } } } : current);
  const addLog = (entries: LogEntry[]) => entries.length && setUi((c) => (c ? { ...c, log: [...c.log, ...entries] } : c));

  /** A skill effect (sound and picture, lib/skillEffects.ts) on a unit, after `delayMs` */
  const showEffect = (effect: string, id: string, delayMs = 0, from?: string) => {
    playSkillSound(effect, delayMs);
    const unit = model.current.units[id];
    if (!unit) return;
    const started = performance.now() + delayMs;
    model.current.effects = model.current.effects.filter((e) => performance.now() - e.started < 3000);
    // an area skill sends one hit per enemy at once: its effect on the caster shows only once
    if (model.current.effects.some((e) => e.effect === effect && e.unit === id && Math.abs(e.started - started) < 150)) return;
    model.current.effects.push({ effect, unit: id, col: unit.col, row: unit.row, started, from });
  };

  const playEvent = async (event: BattleEvent, paced: boolean) => {
    const units = model.current.units;
    switch (event.type) {
      case "move": {
        const unit = units[event.unit];
        if (!unit) return;
        startWalk(unit, event.path, event.facing);
        // one step sound for every tile walked, as the unit leaves it (the path starts at its own tile)
        for (let step = 0; step < event.path.length - 1; step++) {
          playSound(unit.team === "player" ? "hero" : unit.sheet, "move", step * WALK_SECONDS_PER_TILE * 1000);
        }
        const [col, row] = event.path[event.path.length - 1];
        patchUnit(event.unit, { col, row, ap: event.ap, bonus_ap: event.bonus_ap, mp: event.mp, facing: event.facing, effects: event.effects });
        addLog(event.log);
        await sleep(walkSeconds(event.path) * 1000 + (paced ? ENEMY_ACTION_DELAY : 0));
        break;
      }
      case "attack": {
        const attacker = units[event.attacker];
        const target = units[event.target];
        if (!attacker || !target) return;
        const skill = skillId(event.skill);
        // a spell with a picture lands when the picture says; anything else, with the weapon's swing
        const travel = skillEffect(`${skill}_fly`) ?? skillEffect(`${skill}_path`);
        const impact = (travel?.impact ?? skillEffect(skill)?.impact ?? 0) * 1000;
        const delay = event.ambient ? 0 : Math.max(POPUP_DELAY, impact);
        // a skill that splashes shows its own picture once, on the chosen target
        const showOwn = !event.splash || event.first;
        if (event.combo) await sleep(400);   // lets the blow before it be seen
        if (!event.ambient) {
          attacker.facing = event.attacker_facing;
          play(attacker, "attack");
          if (event.first) {
            showEffect(`${skill}_cast`, event.attacker);
            showEffect(`${skill}_fly`, event.target, 0, event.attacker);
            showEffect(`${skill}_path`, event.target, 0, event.attacker);
          }
          // a spell's own picture starts with the cast (it falls or flies in), a weapon skill's with the blow
          if (showOwn) showEffect(skill, event.target, travel ? delay : event.spell ? 0 : delay);
          if (attacker.team !== "player") playSound(attacker.sheet, "attack");
          else if (attacker.weapon && !event.spell) {
            playWeaponSound(attacker.weapon, "attack");
            if (!event.miss) playWeaponSound(attacker.weapon, "hit", delay);
          }
        }
        if (!event.miss) showEffect(`${skill}_hit`, event.target, delay);
        // the target's sound comes with the damage number
        if (!event.miss || event.dead) {
          playSound(target.team === "player" ? "hero" : target.sheet, event.dead ? "die" : "damage", delay);
        }
        if (event.dead) play(target, "dead");
        else if (!event.miss) {
          target.facing = event.target_facing;
          play(target, "hurt");
        }
        const sheet = model.current.sheets[target.sheet];
        const now = performance.now();
        model.current.popups = model.current.popups.filter((p) => now - p.started < 1100);
        model.current.popups.push({
          id: ++popupId.current, col: target.col, row: target.row, head: sheet ? headHeight(target, sheet) : 60,
          amount: event.damage, miss: event.miss, critical: event.critical, blocked: event.blocked, fromPlayer: event.from_player, started: now + delay,
        });
        patchUnit(event.attacker, { ap: event.attacker_ap, bonus_ap: event.attacker_bonus_ap, facing: event.attacker_facing });
        patchUnit(event.target, { hp: event.target_hp, facing: event.target_facing, effects: event.target_effects });
        addLog(event.log);
        await sleep(paced ? Math.max(ENEMY_ACTION_DELAY, event.ambient ? 0 : impact) : 0);
        break;
      }
      case "effect": {
        const caster = units[event.caster];
        if (!caster) return;
        caster.facing = event.facing;
        showEffect(`${skillId(event.skill)}_cast`, event.caster);
        showEffect(skillId(event.skill), event.target);
        patchUnit(event.caster, { ap: event.ap, bonus_ap: event.bonus_ap, facing: event.facing });
        patchUnit(event.target, { effects: event.effects });
        addLog(event.log);
        await sleep(paced ? ENEMY_ACTION_DELAY : 0);
        break;
      }
      case "wall": {
        const caster = units[event.caster];
        if (!caster) return;
        caster.facing = event.facing;
        play(caster, "attack");
        playSkillSound(`${skillId(event.skill)}_cast`);
        model.current.walls = event.walls;
        patchUnit(event.caster, { ap: event.ap, bonus_ap: event.bonus_ap, facing: event.facing });
        addLog(event.log);
        await sleep(paced ? ENEMY_ACTION_DELAY : 0);
        break;
      }
      case "heal": {
        const caster = units[event.caster];
        const target = units[event.target];
        if (!caster || !target) return;
        if (!event.ambient) {
          caster.facing = event.facing;
          showEffect(`${skillId(event.skill)}_cast`, event.caster);
          showEffect(skillId(event.skill), event.target);
        }
        const sheet = model.current.sheets[target.sheet];
        model.current.popups.push({
          id: ++popupId.current, col: target.col, row: target.row, head: sheet ? headHeight(target, sheet) : 60,
          amount: event.amount, heal: true, miss: false, critical: false, blocked: false, fromPlayer: true,
          started: performance.now(),
        });
        patchUnit(event.caster, { ap: event.ap, bonus_ap: event.bonus_ap });
        patchUnit(event.target, { hp: event.target_hp, effects: event.effects });
        addLog(event.log);
        await sleep(paced ? ENEMY_ACTION_DELAY : 0);
        break;
      }
      case "thaw": {
        patchUnit(event.unit, { effects: event.effects });
        addLog(event.log);
        await sleep(paced ? ENEMY_ACTION_DELAY : 0);
        break;
      }
      case "turn": {
        model.current.walls = event.walls;
        for (const id of event.removed) delete units[id];
        setUi((current) => {
          if (!current) return current;
          const remaining = { ...current.units };
          for (const id of event.removed) delete remaining[id];
          remaining[event.unit] = { ...remaining[event.unit], ap: event.ap, bonus_ap: event.bonus_ap, mp: event.mp, ap_charge: event.ap_charge, effects: event.effects };
          return { ...current, units: remaining, currentUnit: event.unit, round: event.round,
                   turnOrder: current.turnOrder.filter((id) => !event.removed.includes(id)) };
        });
        await sleep(paced ? ENEMY_ACTION_DELAY : 0);
        break;
      }
      case "end":
        addLog(event.log);
        setUi((current) => (current ? { ...current, winner: event.winner } : current));
        break;
    }
  };

  /** Sends an action, plays its events and then takes the backend's state as the truth. */
  const run = useCallback(async (request: () => Promise<BattleReply>, paced: boolean): Promise<void> => {
    setUi((current) => (current ? { ...current, locked: true } : current));
    try {
      const reply = await request();
      const received = performance.now();
      rememberSheets(reply.state.sheets);
      for (const event of reply.events) {
        if (closed.current) return;
        await playEvent(event, paced);
      }
      if (closed.current) return;
      syncModel(reply.state);
      for (const [id, unit] of Object.entries(reply.state.units)) { // the truth, without cutting a running animation
        const visual = model.current.units[id];
        if (visual && visual.anim !== "walk") { visual.col = unit.col; visual.row = unit.row; }
      }
      setUi(toUi(reply.state, false, received));
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        setError("This battle is over.");
        return;
      }
      if (e instanceof ApiError && e.status === 409 && /expired/.test(e.detail)) {
        await battles.timeout(battleId).then((reply) => playReply(reply)).catch(() => {});
        return;
      }
      // a refused action changed nothing; a 409 on the clock call means the backend's clock still has time: ask again
      const retry = e instanceof ApiError && e.status === 409 ? performance.now() + 1500 : null;
      setUi((current) => (current ? { ...current, locked: false, deadline: retry ?? current.deadline } : current));
      if (e instanceof ApiError && e.status === 0) setError("Connection lost. Try again.");
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [battleId, syncModel]);

  const playReply = (reply: BattleReply): Promise<void> => run(() => Promise.resolve(reply), true);

  const move = useCallback((col: number, row: number) => run(() => battles.move(battleId, col, row), false), [battleId, run]);
  const attack = useCallback((targetId: string, skill: string) =>
    run(() => battles.attack(battleId, targetId, skill), false), [battleId, run]);
  const endTurn = useCallback(() => run(() => battles.endTurn(battleId), true), [battleId, run]);
  const timeout = useCallback(() => run(() => battles.timeout(battleId), true), [battleId, run]);

  // the hero's clock reached zero: the backend ends the turn when its own clock agrees
  const heroTurn = !!ui && !ui.winner && ui.units[ui.currentUnit]?.team === "player";
  const deadline = ui?.deadline ?? 0;
  const locked = ui?.locked ?? true;
  useEffect(() => {
    if (!heroTurn || locked) return;
    const id = setTimeout(timeout, Math.max(0, deadline - performance.now()) + 50);
    return () => clearTimeout(id);
  }, [heroTurn, locked, deadline, timeout]);

  // the end: let the last hit and the death animation play, settle the hunt and go back to the map
  const winner = ui?.winner ?? null;
  useEffect(() => {
    if (!winner || finishing.current) return;
    finishing.current = true;
    (async () => {
      await sleep(END_DELAY);
      if (closed.current) return;
      onFinished();
    })();
  }, [winner]); // eslint-disable-line react-hooks/exhaustive-deps

  return { ui, model, error, move, attack, endTurn };
}
