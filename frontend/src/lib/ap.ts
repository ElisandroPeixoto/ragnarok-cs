import type { BattleUnit, Skill } from "../types";

/** The AP the unit has for a skill: ASPD's extra pays only for some of them (the server decides which). */
export const usableAp = (unit: BattleUnit, skill: Skill) => unit.ap + (skill.uses_bonus_ap ? unit.bonus_ap ?? 0 : 0);
