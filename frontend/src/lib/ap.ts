import type { BattleState, BattleUnit, Skill } from "../types";

/** The skill as this unit uses it (each hero has its own levels). */
export const skillOf = (state: BattleState, unit: BattleUnit, name: string): Skill => unit.skill_data?.[name] ?? state.skills[name];

/** The AP the unit has for a skill: ASPD's extra pays only for some of them (the server decides which). */
export const usableAp = (unit: BattleUnit, skill: Skill) => unit.ap + (skill.uses_bonus_ap ? unit.bonus_ap ?? 0 : 0);
