import { http } from "./client";
import type {
  Appearance, Attributes, Dialogue, Quest, Gender, BattleRecord, BattleReply, BattleResult, BattleState, Character, GameConfig, GameMap, MonsterSpot, InventoryEntry, MapSummary, Port, SheetData, WikiClass, WikiQuest,
} from "../types";

export const characters = {
  list: () => http.get<Character[]>("/characters/"),
  get: (id: number) => http.get<Character>(`/characters/${id}`),
  create: (name: string, gender: Gender, hair: number) =>
    http.post<Character>("/characters/", { name, gender, hair }),
  setAttributes: (id: number, attributes: Attributes) => http.put<Character>(`/characters/${id}/attributes`, attributes),
  setSkills: (id: number, levels: Record<string, number>) => http.put<Character>(`/characters/${id}/skills`, { levels }),
  setParty: (id: number, members: number[]) => http.put<Character>(`/characters/${id}/party`, { members }),
  sit: (id: number) => http.post<Character>(`/characters/${id}/sit`),
  stand: (id: number) => http.del<Character>(`/characters/${id}/sit`),
  remove: (id: number) => http.del(`/characters/${id}`),
  /** The last 10 hunts, newest first. */
  battles: (id: number) => http.get<BattleRecord[]>(`/characters/${id}/battles`),
  /** What an NPC of the current map says now. */
  dialogue: (id: number, npc: string) => http.post<Dialogue>(`/characters/${id}/dialogue`, { npc }),
  /** Pays for a bed, restores the HP and leaves the character sitting. */
  sleep: (id: number, npc: string) => http.post<Character>(`/characters/${id}/sleep`, { npc }),
  /** The last page was reached: starts the dialogue's quest or moves it on. */
  finishDialogue: (id: number, npc: string) =>
    http.post<{ started: Quest | null; updated: Quest | null; completed: Quest | null; received: string | null;
                exp: number; level_up: number | null; character: Character }>(`/characters/${id}/dialogue/finish`, { npc }),
  pinQuest: (id: number, questId: string, pinned: boolean) => http.put<Character>(`/characters/${id}/quests/${questId}`, { pinned }),
  /** Gives the quest up; its NPC offers it again. */
  dropQuest: (id: number, questId: string) => http.del<Character>(`/characters/${id}/quests/${questId}`),
  /** Moves to a map the current one leads to. */
  travel: (id: number, mapId: string) => http.post<Character>(`/characters/${id}/travel`, { map_id: mapId }),
};

export const maps = {
  spots: (mapId: string, characterId: number) => http.get<MonsterSpot[]>(`/maps/${mapId}/spots?character_id=${characterId}`),
  list: () => http.get<MapSummary[]>("/maps/"),
  get: (id: string, signal?: AbortSignal) => http.get<GameMap>(`/maps/${id}`, signal),
};

export const inventory = {
  list: (characterId: number) => http.get<InventoryEntry[]>(`/characters/${characterId}/inventory`),
  move: (characterId: number, fromSlot: string, toSlot: string) =>
    http.post<InventoryEntry[]>(`/characters/${characterId}/inventory/move`, { from_slot: fromSlot, to_slot: toSlot }),
  equip: (characterId: number, fromSlot: string) =>
    http.post<InventoryEntry[]>(`/characters/${characterId}/inventory/equip`, { from_slot: fromSlot }),
  unequip: (characterId: number, fromSlot: string) =>
    http.post<InventoryEntry[]>(`/characters/${characterId}/inventory/unequip`, { from_slot: fromSlot }),
  destroy: (characterId: number, entryId: number) =>
    http.del<InventoryEntry[]>(`/characters/${characterId}/inventory/${entryId}`),
  sell: (characterId: number, lines: { entry_id: number; amount: number }[]) =>
    http.post<{ total: number; completed: string | null; character: Character; inventory: InventoryEntry[] }>(
      `/characters/${characterId}/inventory/sell`, { items: lines }),
};

export const battles = {
  start: (characterId: number, mapId: string, spotId: string) =>
    http.post<BattleReply>("/battles/", { character_id: characterId, map_id: mapId, spot_id: spotId }),
  get: (id: string) => http.get<BattleState>(`/battles/${id}`),
  move: (id: string, col: number, row: number) => http.post<BattleReply>(`/battles/${id}/move`, { col, row }),
  attack: (id: string, targetId: string, skill: string) =>
    http.post<BattleReply>(`/battles/${id}/attack`, { target_id: targetId, skill }),
  endTurn: (id: string) => http.post<BattleReply>(`/battles/${id}/end-turn`),
  timeout: (id: string) => http.post<BattleReply>(`/battles/${id}/timeout`),
  finish: (id: string) => http.post<BattleResult>(`/battles/${id}/finish`),
  leave: (id: string) => http.del(`/battles/${id}`),
};

export const game = {
  config: () => http.get<GameConfig>("/game/config"),
  appearance: () => http.get<Appearance>("/game/appearance"),
  wiki: () => http.get<{ classes: WikiClass[]; quests: WikiQuest[] }>("/game/wiki"),
};

export const ports = {
  get: () => http.get<Port>("/ports/"),
  sail: (characterId: number, destination: string) =>
    http.post<{ character: Character }>("/ports/sail", { character_id: characterId, destination }),
};

export const sprites = {
  get: (name: string) => http.get<SheetData>(`/sprites/${name}`),
};
