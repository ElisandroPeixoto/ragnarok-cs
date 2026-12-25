import { Anchor, Home, MapPin, Swords, Trees, type LucideIcon } from "lucide-react";
import type { GameMap, Place } from "../types";

// MapPlaceModel.icon keys -> icons
const PLACE_ICONS: Record<string, LucideIcon> = {
  square: Trees, port: Anchor, house: Home, building: MapPin, exit: MapPin, training: Swords,
};
export const placeIcon = (key: string | undefined): LucideIcon => PLACE_ICONS[key ?? ""] ?? MapPin;

export interface Route {
  key: string | number;
  name: string;
  levelRange?: string;
  zone?: string;
  detail?: string | null;
  mapId: string | null; // null = the map behind it does not exist yet: listed, without the travel arrow
  icon: string;
  building: boolean;
  seconds: number | null; // null = the backend decides (it knows each route's walking time)
}

/** Exits (to other maps) first, then buildings; connections without an exit marker go last. */
export function buildRoutes(map: GameMap): Route[] {
  const routes: Route[] = [];
  for (const place of map.places) {
    if (place.kind !== "exit") continue;
    const target = place.target;
    routes.push(target
      ? { key: place.id, name: target.name, levelRange: target.level_range, zone: target.zone, detail: place.direction,
          mapId: target.map_id, icon: place.icon, building: target.is_building, seconds: place.travel_seconds }
      : { key: place.id, name: place.name, detail: place.direction, mapId: null, icon: place.icon, building: false, seconds: null });
  }
  const linked = new Set(routes.map((route) => route.mapId));
  for (const place of map.places) {
    if (place.kind === "building") {
      routes.push({ key: place.id, name: place.name, zone: "safe", detail: "Building", mapId: null, icon: place.icon,
                    building: true, seconds: 0 });
    }
  }
  for (const link of map.navigation) {
    if (!linked.has(link.map_id)) {
      routes.push({ key: `map:${link.map_id}`, name: link.name, levelRange: link.level_range, mapId: link.map_id,
                    icon: "exit", building: link.map_id === map.parent_map?.map_id, seconds: null });
    }
  }
  return routes;
}

export const npcsHere = (map: GameMap, areaId: number | null) => map.npcs.filter((npc) => npc.place_id === areaId);

/** The first area with someone in it, else the first area. */
export function defaultAreaId(areas: Place[], map: GameMap): number | null {
  const occupied = new Set(map.npcs.map((npc) => npc.place_id));
  return (areas.find((area) => occupied.has(area.id)) ?? areas[0])?.id ?? null;
}
