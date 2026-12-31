// Shapes of what the backend sends (docs/endpoints-backend.md). The client has no game rules: it only shows these.

export type Gender = "male" | "female";

export interface Appearance {
  genders: { id: Gender; hairs: { hair: number; head: string; sheet: string }[] }[];
}

export interface WikiClass {
  name: string;
  description: string;
  skills: { name: string; icon: string; description: string; ap_cost: number; range: number; passive: boolean }[];
  characters: { gender: Gender; sheet: string }[];
}

export interface WikiQuest {
  id: string;
  title: string;
  giver: string;
  where: string;
  /** the quest to finish first */
  requires: string | null;
  exp: number;
  steps: { objective: string; where: string; description: string; goals: string[] }[];
}

export type AttributeId = "str" | "agi" | "vit" | "int" | "dex" | "luk";
export type Attributes = Record<AttributeId, number>;

export interface CharacterStats {
  max_hp: number;
  hp_regen: number;
  aspd: number;
  defense: number;
  magic_defense: number;
  attack: number;
  magic_attack: number;
  long_range_attack: number;
  cast_reduction: number;
  critical: number;
  hit: number;
  flee: number;
}

export interface Character {
  id: number;
  name: string;
  job: string;
  level: number;
  exp: number;
  hp: number;
  max_hp: number;
  /** AP gained each turn: the class's, +1 every 10 levels */
  base_ap: number;
  /** tiles walked per turn: the class's */
  base_mp: number;
  attributes: Attributes;
  /** points still free to spend */
  attribute_points: number;
  stats: CharacterStats;
  /** what the equipment adds to `stats` (already counted there) */
  gear_bonus: Partial<Record<keyof CharacterStats, number>>;
  skills: CharacterSkill[];
  skill_points: number;
  /** the companions' ids */
  party: number[];
  /** the quests in progress */
  quest_log: Quest[];
  /** the quest icon of the current map's NPCs, by name */
  quest_marks: Record<string, "offer" | "active">;
  zeny: number;
  current_map: string;
  current_map_id: string;
  /** "<body sheet>+<head sheet>" */
  sheet: string | null;
  avatar: string | null;
  head: string | null;
  gender: Gender;
  hair: number;
  sitting: boolean;
  /** a usable weapon is equipped: a hunt needs one */
  armed: boolean;
  exp_progress: number;
  exp_needed: number;
  exp_next_level: number;
}

export interface Item {
  id: string;
  name: string;
  type: string;
  description: string;
  drop_rate: number;
  sell_price: number;
  /** only this class may equip it */
  job: string | null;
  /** cannot be sold or destroyed (the starting weapon) */
  permanent: boolean;
  icon: string | null;
  collection: string | null;
  /** what it adds when equipped, one line each ("Defense +1") */
  bonus: string[];
}

export interface InventoryEntry {
  id: number;
  slot: string;
  amount: number;
  item: Item;
}

export interface PlaceTarget {
  map_id: string;
  name: string;
  level_range: string;
  zone: string;
  is_building: boolean;
}

export interface Place {
  id: number;
  name: string;
  kind: "area" | "building" | "exit";
  icon: string;
  x: number;
  y: number;
  direction: string | null;
  target: PlaceTarget | null;
}

export interface Npc {
  name: string;
  image: string;
  place_id: number | null;
  greeting: string;
  role: string | null;
  /** has lines to say (POST /characters/{id}/dialogue) */
  dialogue: boolean;
  /** offers a bed for this many zeny (POST /characters/{id}/sleep) */
  rest_cost: number | null;
}

export interface Dialogue {
  npc: string;
  art: string;
  pages: string[];
  /** the quest that reaching the last page starts or moves on */
  quest: string | null;
  /** what reaching the last page does to it: starts it or ends its current step */
  action: "accept" | "advance" | null;
}

export interface Quest {
  objective: string;
  /** the map where the current step is done */
  where: string;
  /** the current step, from 1, of how many */
  step: number;
  steps: number;
  id: string;
  title: string;
  giver: string;
  description: string;
  status: "active" | "completed";
  /** what the current step counts */
  goals: { label: string; have: number; need: number }[];
  /** the goals are met: speaking with the NPC ends the step */
  ready: boolean;
  /** where it was received */
  map: string;
  /** its title is shown on the map screen */
  pinned: boolean;
}

/** What the monster's Details pop up shows */
export interface MonsterDetails {
  max_hp: number;
  base_ap: number;
  base_mp: number;
  ai: string;
  attack: number;
  magic_attack: number;
  long_range_attack: number;
  defense: number;
  magic_defense: number;
  hit: number;
  flee: number;
  critical: number;
  aspd: number;
  cast_reduction: number;
  hp_regen: number;
}

/** A group of monsters on the map, hunted as one */
export interface MonsterSpot {
  id: string;
  tile: [number, number];
  /** their names, one per monster */
  monsters: string[];
}

export interface MapMonster {
  name: string;
  sheet: string;
  level: number;
  base_exp: number;
  spawn_rate: number;
  details: MonsterDetails;
}

export interface Navigation {
  name: string;
  map_id: string;
  level_range: string;
}

/** The tiles the character walks on over the town map (backend/core/map_grid.py) */
export interface MapGrid {
  width: number;
  height: number;
  origin_x: number;
  origin_y: number;
  tile_width: number;
  tile_height: number;
  tiles: [number, number][];
  places: Record<number, [number, number]>; // place id -> the tile to walk to
  npcs: Record<string, [number, number]>;
  spawn: [number, number];
  /** where a sleeper wakes up; not walkable */
  beds: [number, number][];
  /** an animated sea: `animation` repeats every `tile` stage pixels under `over`, the map with the sea see-through */
  water?: { over: string; animation: string; tile: number } | null;
  /** a small picture of the map covering the stage rectangle x, y, width, height (`size`: its own pixels) */
  minimap?: { image: string; x: number; y: number; width: number; height: number; size: [number, number] } | null;
  /** tables, chandeliers and the like, drawn over the characters: `parts` are [atlas x, atlas y, width, height, x, y,
   *  depth] in stage pixels, `depth` being stacked against the characters' feet */
  front?: { image: string; size: [number, number]; parts: number[][] } | null;
}

export interface GameMap {
  id: string;
  name: string;
  level_range: string;
  town_image: string | null;
  background_image: string | null;
  about: string;
  zone: string;
  parent_map: { map_id: string; name: string } | null;
  grid: MapGrid | null; // null = no walking (a building's inside)
  places: Place[];
  npcs: Npc[];
  monsters: MapMonster[];
  navigation: Navigation[];
}

export interface MapSummary {
  id: string;
  name: string;
}

// ---------- sprite sheets ----------
export interface Clip {
  row: number;
  frames: number;
  fps: number;
  loop: boolean;
  hold_last?: boolean;
  box?: [number, number, number, number] | null; // x, y, w, h of the drawn area inside the frame
  /** body sheets: per frame, how far the head moves from where the head sheet draws it */
  head_offset?: [number, number][];
}

export interface SheetData {
  src: string;
  frame_w: number;
  frame_h: number;
  cols: number;
  rows: number;
  anchor_x: number;
  anchor_y: number;
  clips: Record<string, Clip>;
}

// ---------- battle ----------
export interface CharacterSkill extends Skill {
  name: string;
  description: string;
  /** 0 = not learned */
  level: number;
  /** 0 = innate (Basic Attack), not levelled */
  max_level: number;
  /** what it does at levels 1..max_level */
  effects: string[];
}

export interface Skill {
  ap_cost: number;
  /** percent of the attacker's attack */
  damage: number;
  range: number;
  icon: string;
  target: "enemy" | "area" | "self" | "ally" | "allies" | "ground" | "passive";
  /** uses the Magic Attack (profile details only) */
  spell?: boolean;
  /** the hero's level of it, in battle */
  level?: number;
  /** the extra AP from ASPD can pay for it */
  uses_bonus_ap?: boolean;
}

export interface BattleUnit {
  name: string;
  job?: string | null;
  team: "player" | "enemy";
  sheet: string;
  avatar?: string | null;
  /** the type of the hero's weapon ("dagger"); picks the attack and hit sounds */
  weapon?: string | null;
  /** the hero's head sheet */
  head?: string | null;
  ai?: string | null;
  level: number;
  offset_x: number;
  offset_y: number;
  hp: number;
  max_hp: number;
  ap: number;
  max_ap: number;
  /** tiles the unit may still walk this turn, out of max_mp */
  mp: number;
  max_mp: number;
  /** the hero only: the extra AP from ASPD (Basic Attack), and the most both kinds add up to */
  bonus_ap?: number;
  ap_cap?: number;
  /** ASPD charge towards the next extra AP, out of 50 */
  ap_charge?: number;
  skills: string[];
  /** a hero's own skills at its levels; what is not here is in BattleState.skills */
  skill_data?: Record<string, Skill>;
  /** skill name -> the round the effect is gone */
  effects?: Record<string, number>;
  col: number;
  row: number;
  facing: string;
}

export interface BoardConfig {
  background_image: string;
  width: number;
  height: number;
  columns: number;
  rows: number;
  tile_width: number;
  tile_height: number;
  origin_x: number;
  origin_y: number;
  blocked_tiles: [number, number][];
}

export interface LogEntry {
  round: number;
  kind: "move" | "attack" | "skill" | "defeat" | "exp" | "end" | "frozen" | "heal" | "steal";
  actor?: string;
  target?: string;
  skill?: string;
  damage?: number;
  miss?: boolean;
  critical?: boolean;
  blocked?: boolean;
  /** a blow from the side or from behind (more damage) */
  angle?: "side" | "back" | null;
  tiles?: number;
  dest?: [number, number];
  exp?: number;
  result?: string;
  /** HP given back */
  amount?: number;
  /** what Steal took (null = it failed) */
  item?: string | null;
}

export interface BattleState {
  id: string;
  map_id: string;
  board: BoardConfig;
  units: Record<string, BattleUnit>;
  turn_order: string[];
  current_unit: string;
  round: number;
  winner: "victory" | "defeat" | null;
  turn_duration: number;
  time_left: number;
  skills: Record<string, Skill>;
  sheets: Record<string, SheetData>;
  log: LogEntry[];
  background_image: string | null;
  reachable: Record<string, [number, number][]>;
  attack_tiles: Record<string, [number, number][]>;
  walls: [number, number][];
}

export type BattleEvent =
  | { type: "effect"; caster: string; target: string; skill: string; facing: string; ap: number; bonus_ap: number;
      effects: Record<string, number>; log: LogEntry[] }
  | { type: "move"; unit: string; path: [number, number][]; facing: string; ap: number; bonus_ap: number; mp: number;
      effects: Record<string, number>; log: LogEntry[] }
  | { type: "wall"; caster: string; skill: string; facing: string; ap: number; bonus_ap: number; walls: [number, number][]; log: LogEntry[] }
  | { type: "thaw"; unit: string; effects: Record<string, number>; log: LogEntry[] }
  | { type: "heal"; caster: string; target: string; skill: string; amount: number; target_hp: number; facing: string;
      ap: number; bonus_ap: number; effects: Record<string, number>; ambient: boolean; log: LogEntry[] }
  | {
      type: "attack";
      attacker: string;
      target: string;
      skill: string;
      damage: number;
      miss: boolean;
      critical: boolean;
      from_player: boolean;
      dead: boolean;
      attacker_facing: string;
      target_facing: string;
      attacker_ap: number;
      attacker_bonus_ap: number;
      target_hp: number;
      target_effects: Record<string, number>;
      /** a further blow of the same use (Double Strafe, Double Attack) */
      combo: boolean;
      blocked: boolean;
      /** false on the other enemies of a skill that hits several */
      first: boolean;
      splash: boolean;
      spell: boolean;
      /** damage from the ground (Fire Wall), not an action of the attacker */
      ambient: boolean;
      log: LogEntry[];
    }
  | { type: "turn"; unit: string; round: number; ap: number; bonus_ap: number; mp: number; ap_charge: number; removed: string[];
      walls: [number, number][]; effects: Record<string, number> }
  | { type: "end"; winner: "victory" | "defeat"; log: LogEntry[] };

export interface BattleReply {
  events: BattleEvent[];
  state: BattleState;
}

export interface Drop {
  item_id: string;
  name: string;
  icon: string | null;
  amount: number;
}

export interface BattleResult {
  victory: boolean;
  damage_dealt: number;
  monsters: { name: string; damage: number }[];
  damage_taken: number;
  exp_gained: number;
  exp_lost: number;
  level_up: number | null;
  drops: Drop[];
  drops_lost: Drop[];
  /** the companions' share */
  party: { name: string; gained: number; lost: number; fallen: boolean; level_up: number | null }[];
  character: Character;
}

/** One hunt of the history (the last 10 of a character) */
export interface BattleRecord {
  id: number;
  /** epoch seconds, when the hunt ended */
  created_at: number;
  map_id: string;
  map_name: string;
  outcome: "victory" | "defeat" | "left";
  rounds: number;
  /** seconds */
  duration: number;
  damage_dealt: number;
  damage_taken: number;
  exp_gained: number;
  exp_lost: number;
  level_up: number | null;
  hp_start: number;
  hp_end: number;
  monsters: { name: string; damage: number; killed: boolean }[];
  drops: { name: string; icon: string | null; amount: number }[];
  stats: {
    hero_hits: number; hero_misses: number; hero_criticals: number;
    monster_hits: number; monster_misses: number; monster_criticals: number;
  };
  log: LogEntry[];
}

export interface PortDestination {
  name: string;
  cost: number;
  map_id: string | null;
  open: boolean;
}

export interface Port {
  destinations: PortDestination[];
}

export interface GameConfig {
  inventory: { rows: number; columns: number; tab_size: number; tabs: string[]; equipment_slots: string[] };
}
