import { http } from "./client";
import type {
  Appearance, Attributes, Gender, BattleRecord, BattleReply, BattleResult, BattleState, Character, GameConfig, GameMap, InventoryEntry, MapSummary, Port, SheetData,
} from "../types";

export const characters = {
  list: () => http.get<Character[]>("/characters/"),
  get: (id: number) => http.get<Character>(`/characters/${id}`),
  create: (name: string, gender: Gender, hair: number) =>
    http.post<Character>("/characters/", { name, gender, hair }),
  setAttributes: (id: number, attributes: Attributes) => http.put<Character>(`/characters/${id}/attributes`, attributes),
  sit: (id: number) => http.post<Character>(`/characters/${id}/sit`),
  stand: (id: number) => http.del<Character>(`/characters/${id}/sit`),
  remove: (id: number) => http.del(`/characters/${id}`),
  /** The last 10 hunts, newest first. */
  battles: (id: number) => http.get<BattleRecord[]>(`/characters/${id}/battles`),
  /** Starts a trip; a route with no walking (a building) arrives at once. */
  travel: (id: number, mapId: string) =>
    http.post<{ seconds: number; arrived: boolean; character: Character }>(`/characters/${id}/travel`, { map_id: mapId }),
  arrive: (id: number) => http.post<Character>(`/characters/${id}/travel/arrive`),
  stopTravel: (id: number) => http.del(`/characters/${id}/travel`),
};

export const maps = {
  list: () => http.get<MapSummary[]>("/maps/"),
  get: (id: string, signal?: AbortSignal) => http.get<GameMap>(`/maps/${id}`, signal),
};

export const inventory = {
  list: (characterId: number) => http.get<InventoryEntry[]>(`/characters/${characterId}/inventory`),
  move: (characterId: number, fromSlot: string, toSlot: string) =>
    http.post<InventoryEntry[]>(`/characters/${characterId}/inventory/move`, { from_slot: fromSlot, to_slot: toSlot }),
  destroy: (characterId: number, entryId: number) =>
    http.del<InventoryEntry[]>(`/characters/${characterId}/inventory/${entryId}`),
  sell: (characterId: number, lines: { entry_id: number; amount: number }[]) =>
    http.post<{ total: number; character: Character; inventory: InventoryEntry[] }>(
      `/characters/${characterId}/inventory/sell`, { items: lines }),
};

export const battles = {
  start: (characterId: number, mapId: string) =>
    http.post<BattleReply>("/battles/", { character_id: characterId, map_id: mapId }),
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
};

export const ports = {
  get: () => http.get<Port>("/ports/"),
  sail: (characterId: number, destination: string) =>
    http.post<{ character: Character }>("/ports/sail", { character_id: characterId, destination }),
};

export const sprites = {
  get: (name: string) => http.get<SheetData>(`/sprites/${name}`),
};
