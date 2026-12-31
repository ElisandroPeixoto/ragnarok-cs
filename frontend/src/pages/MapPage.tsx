import { useEffect, useState } from "react";
import { useLocation, useNavigate, useNavigationType, useParams } from "react-router-dom";
import { BedDouble, Ship, ArrowUpRight, Compass, Building2, Info, PawPrint, Pin, ShieldCheck } from "lucide-react";
import { battles, characters, maps } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { SitButton } from "../components/SitButton";
import { TownMap } from "../components/TownMap";
import { MiniMap } from "../components/MiniMap";
import { MapWalkLayer } from "../components/MapWalkLayer";
import { useArrowKeys } from "../components/useArrowKeys";
import { useWalker } from "../components/useWalker";
import { Button, Centered, Dialog, Spinner, Window } from "../components/ui";
import { RequireCharacter } from "../components/RequireCharacter";
import { BattleResultDialog } from "../dialogs/BattleResultDialog";
import { MonsterDetailsDialog } from "../dialogs/MonsterDetailsDialog";
import { NpcDialogue } from "../dialogs/NpcDialogue";
import { PortDialog } from "../dialogs/PortDialog";
import { QuestDialog } from "../dialogs/QuestDialog";
import { TradeDialog } from "../dialogs/TradeDialog";
import { assetUrl } from "../lib/format";
import { buildRoutes, type Route } from "../lib/places";
import { besideTile, findPath, sameTile, type Tile } from "../lib/tileWalk";
import { pixelToTile, tileToPixel } from "./battle/model";
import { useSession } from "../state/session";
import type { BattleResult, Dialogue, GameMap, MapMonster, MonsterSpot, Npc, Place } from "../types";

function ZoneTag({ zone }: { zone: string }) {
  // only safe zones are labeled: any other zone shows nothing
  return zone === "safe" ? <span className="zone-tag"><ShieldCheck size={14} /> Safe Zone</span> : null;
}

/** The map's name, over the top left corner of the map */
function TitleCard({ map }: { map: GameMap }) {
  const level = map.level_range && map.level_range !== "-" ? map.level_range : "";
  return (
    <header className="title-card">
      <div className="title-row">
        <h1>{map.name}</h1>
        <ZoneTag zone={map.zone} />
      </div>
      {level && <div>Recommended Level: {level}</div>}
      {map.parent_map && <div className="parent"><Building2 size={12} /> {map.parent_map.name}</div>}
    </header>
  );
}

/** The titles of the pinned quests, on the left side of the map */
function PinnedQuests({ onOpen }: { onOpen: (questId: string) => void }) {
  const pinned = useSession().character!.quest_log.filter((quest) => quest.pinned);
  if (!pinned.length) return null;
  return (
    <ul className="pinned-quests" aria-label="Pinned quests">
      {pinned.map((quest) => (
        <li key={quest.id}><button type="button" onClick={() => onOpen(quest.id)}><Pin size={12} aria-hidden /> {quest.title}</button></li>
      ))}
    </ul>
  );
}

function AreaCard({ picture, title, subtitle, actions }: {
  picture: React.ReactNode; title: string; subtitle: React.ReactNode; actions: React.ReactNode;
}) {
  return (
    <div className="area-card">
      <div className="area-picture">{picture}</div>
      <div className="area-info"><h3>{title}</h3>{subtitle}<div className="area-actions">{actions}</div></div>
    </div>
  );
}

function NpcCard({ npc, onSell, onTalk }: { npc: Npc; onSell: (npc: Npc) => void; onTalk: (npc: Npc) => void }) {
  let actions: React.ReactNode;
  if (npc.role === "vendor") {
    actions = (<>
      <Button kind="bevel" disabled title="Nothing for sale yet">Buy</Button>
      <Button kind="bevel" onClick={() => onSell(npc)}>Sell</Button>
    </>);
  } else if (npc.role === "sailor" || npc.dialogue) {
    actions = <Button kind="bevel" onClick={() => onTalk(npc)}>Talk</Button>;
  } else {
    actions = <Button kind="bevel" disabled title="Coming soon">Talk</Button>;
  }
  return (
    <AreaCard picture={<img className="npc-sprite" data-npc={npc.name.toLowerCase().replace(/\s+/g, "-")} src={assetUrl(npc.image)} alt={npc.name} />} title={npc.name}
              subtitle={<p className="greeting">{npc.greeting}</p>} actions={actions} />
  );
}

/** The ways out, over the map: choosing one walks the character there and on to the other map */
function RouteList({ routes, selected, onTravel }: {
  routes: Route[]; selected: string | number | null; onTravel: (route: Route) => void;
}) {
  return (
    <nav className="map-routes" aria-label="Routes">
      {routes.map((route) => (
        <button key={route.key} type="button" className={`map-route ${route.key === selected ? "selected" : ""}`}
                title={`Go to ${route.name}`} disabled={!route.mapId} onClick={() => onTravel(route)}>
          <ArrowUpRight size={14} aria-hidden />
          <span>
            <strong>{route.name}</strong>
            <small>{[route.detail, route.levelRange && `Lv ${route.levelRange.replace(/ /g, "")}`].filter(Boolean).join(" · ")}</small>
          </span>
        </button>
      ))}
    </nav>
  );
}

function MapScreen({ map }: { map: GameMap }) {
  const navigate = useNavigate();
  const { character, select, update, pendingResult, setResult: setPendingResult } = useSession();
  const places = map.places;
  const routes = buildRoutes(map);
  const [routeKey, setRouteKey] = useState<string | number | null>(null);
  const [result, setResult] = useState<BattleResult | null>(() => pendingResult());
  useEffect(() => setPendingResult(null), []); // eslint-disable-line react-hooks/exhaustive-deps
  // the weapon may have been taken off or put on in the inventory since the character was loaded
  useEffect(() => {
    if (character) characters.get(character.id).then(update).catch(() => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [monsterDetails, setMonsterDetails] = useState<MapMonster | null>(null);
  const [showMonsters, setShowMonsters] = useState(false);
  const [spots, setSpots] = useState<MonsterSpot[]>([]);
  const [spotId, setSpotId] = useState<string | null>(null);
  const [clicked, setClicked] = useState<{ tile: Tile; at: number } | null>(null);
  const [vendor, setVendor] = useState<Npc | null>(null);
  const [sailor, setSailor] = useState<Npc | null>(null);
  const [dialogue, setDialogue] = useState<Dialogue | null>(null);
  const [asleep, setAsleep] = useState(false);
  const [woke, setWoke] = useState(0);   // nights slept here: each one brings the camera to the bed
  const [questId, setQuestId] = useState("");
  const quest = character!.quest_log.find((each) => each.id === questId);
  const [error, setError] = useState("");

  const indoor = !!map.parent_map;
  const characterId = character!.id;

  const walker = useWalker(map, characterId);

  const loadSpots = () => {
    if (map.grid && map.monsters.length) maps.spots(map.id, characterId).then(setSpots).catch(() => {});
  };
  useEffect(loadSpots, [map, characterId]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Walking on the map stands a seated character up, as travelling and hunting do. */
  const walkTo = (tile: Tile) => {
    if (character!.sitting) {
      characters.stand(characterId).then(update).catch(() => {});
      update({ ...character!, sitting: false });
    }
    return walker.walkTo(tile);
  };

  /** Goes to another map: the character walks to the way out and, once there, is on the other side. */
  const travel = async (route: Route) => {
    if (!route.mapId) return;
    setError("");
    const ways = map.places.filter((place) => place.target?.map_id === route.mapId);
    const exit = ways.find((place) => place.id === route.key) ?? ways[0];
    const tile = exit && map.grid?.places[exit.id];
    // from a room that only a portal leads out of there is no walking to the way out: the route is taken at once
    const here = walker.pose();
    const walkable = tile && findPath(walker.free, [Math.round(here.col), Math.round(here.row)], tile);
    if (walkable && !(await walkTo(tile))) return; // another order replaced the walk
    try {
      const moved = await characters.travel(characterId, route.mapId);
      walker.leaveBy(exit ? ways.indexOf(exit) : 0);
      update(moved);
      navigate(`/map/${route.mapId}`, { replace: true });   // the map left behind is not a place to go back to
    } catch (e) {
      // the character is not where this screen shows it: back to the character selection
      if (e instanceof ApiError && e.detail.startsWith("There is no way")) return select(null);
      setError(e instanceof ApiError ? e.detail : "Could not travel.");
    }
  };

  /** The route of the way out on a tile, if it is one */
  const routeAt = (tile: Tile) => {
    const exit = map.places.find((place) => place.target && map.grid!.places[place.id]
      && sameTile(map.grid!.places[place.id], tile));
    return exit && routes.find((each) => each.key === exit.id);
  };

  /** The portal into this same map on a tile, if there is one */
  const warpAt = (tile: Tile) => map.grid?.warps.find((warp) => sameTile(warp.at, tile));

  /** A tile was chosen: walk there, and on a way out or a portal go through it. */
  const goTo = (tile: Tile) => {
    const route = routeAt(tile);
    const warp = warpAt(tile);
    if (warp) {
      walkTo(tile).then((arrived) => {
        if (!arrived) return;
        walker.place(warp.to, true);
        setWoke((jumps) => jumps + 1);   // brings the camera along
      });
    } else if (route?.mapId) {
      setRouteKey(route.key);
      travel(route);
    } else {
      walkTo(tile);
    }
  };

  const portals = [
    ...map.places.flatMap((place) => {
      const tile = place.target && map.grid?.places[place.id];
      return tile ? [{ id: place.id, name: place.target!.name, tile }] : [];
    }),
    // ids of their own: below zero, never a place's
    ...(map.grid?.warps ?? []).map((warp, index) => ({ id: -1 - index, name: "the next room", tile: warp.at })),
  ];

  const CAMERA_HEIGHT = 25; // the view centers on the body, a little above the feet
  const focus = map.grid ? {
    moving: walker.walking,
    at: (): [number, number] => {
      const here = walker.pose();
      const [x, y] = tileToPixel(here.col, here.row, map.grid!);
      return [x / map.grid!.width, (y - CAMERA_HEIGHT) / map.grid!.height];
    },
  } : undefined;

  const tileAt = (x: number, y: number): Tile => pixelToTile(x * map.grid!.width, y * map.grid!.height, map.grid!);
  const onTap = (x: number, y: number) => {
    setSpotId(null);
    const tile = tileAt(x, y);
    if (!walker.free.has(`${tile[0]},${tile[1]}`)) return;
    setClicked({ tile, at: performance.now() });
    goTo(tile);
  };

  // the arrow keys walk a step at a time; a way out is gone through, as when it is clicked
  useArrowKeys(async ([dc, dr]) => {
    if (!map.grid || asleep) return false;
    const off = walker.wayOff();
    if (off) return walkTo(off);   // on a bed: any arrow gets down first
    const here = walker.pose();
    const [col, row] = [Math.round(here.col), Math.round(here.row)];
    // against a wall on a diagonal or straight step: slide along it if one of its halves is free
    const next = ([[dc, dr], [dc, 0], [0, dr]] as Tile[])
      .map(([c, r]): Tile => [col + c, row + r])
      .find(([c, r]) => (c !== col || r !== row) && walker.free.has(`${c},${r}`));
    if (!next) return false;
    setSpotId(null);
    if (routeAt(next)?.mapId || warpAt(next)) {
      goTo(next);
      return false;
    }
    return walkTo(next);
  });

  /** Walks up to the NPC and then does what it offers. */
  const visit = async (npc: Npc) => {
    const here = walker.pose();
    const from: Tile = [Math.round(here.col), Math.round(here.row)];
    const sides = besideTile(walker.free, map.grid!.npcs[npc.name])
      .map((tile) => ({ tile, steps: findPath(walker.free, from, tile)?.length ?? Infinity }))
      .sort((a, b) => a.steps - b.steps);
    if (!sides.length || !(await walkTo(sides[0].tile))) return;
    if (npc.role === "vendor") setVendor(npc);
    if (npc.dialogue) talk(npc);   // the Sailor's dialogue offers the trip too
    else if (npc.role === "sailor") setSailor(npc);
  };

  const talk = async (npc: Npc) => {
    setError("");
    try {
      setDialogue(await characters.dialogue(characterId, npc.name));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not talk.");
    }
  };

  /** The screen goes dark, the night is paid and the character shows up sitting on one of the beds. */
  const sleep = async (npc: Npc) => {
    const pause = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));
    setDialogue(null);
    setError("");
    setAsleep(true);
    await pause(900);
    try {
      const updated = await characters.sleep(characterId, npc.name);
      const beds = map.grid?.beds ?? [];
      if (beds.length) walker.place(beds[Math.floor(Math.random() * beds.length)]);
      update(updated);
      setWoke((nights) => nights + 1);
      await pause(900);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not sleep.");
    }
    setAsleep(false);
  };

  // what the NPC speaking offers besides the talk
  const speaker = map.npcs.find((npc) => npc.name === dialogue?.npc);
  const offer = speaker?.role === "sailor"
    ? { greeting: speaker.greeting, label: "Travel", icon: <Ship size={16} />,
        go: () => { setDialogue(null); setSailor(speaker); } }
    : speaker?.rest_cost != null
      ? { greeting: speaker.greeting, label: `Sleep (${speaker.rest_cost}z)`, icon: <BedDouble size={16} />,
          disabled: character!.zeny < speaker.rest_cost ? "You do not have enough zeny." : undefined,
          go: () => sleep(speaker) }
      : undefined;

  const onPlace = (place: Place) => {
    if (place.kind !== "area") setRouteKey(place.id);
    const tile = map.grid?.places[place.id];
    if (tile) goTo(tile);
  };

  const hunt = async (spot: string) => {
    setError("");
    try {
      const reply = await battles.start(characterId, map.id, spot);
      update({ ...character!, sitting: false });   // the server stood the character up
      navigate(`/battle/${reply.state.id}`, { state: { reply } });
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not start the hunt.");
      characters.get(characterId).then(update).catch(() => {});
      setSpotId(null);
      loadSpots();
    }
  };

  const isSelected = (place: Place) => place.id === routeKey;

  const actions = (
    <div className="map-actions" onPointerDown={(event) => event.stopPropagation()}>
      <SitButton disabled={walker.walking} onError={setError} />
      {map.monsters.length > 0 && (
        <button type="button" className="round map-info" title="Info" aria-label="Info: monsters of this map"
                onClick={() => setShowMonsters(true)}>
          <Info size={18} />
        </button>
      )}
    </div>
  );
  const routeList = (
    <RouteList routes={routes} selected={routeKey}
               onTravel={(route) => { setRouteKey(route.key); travel(route); }} />
  );
  // outdoors there is nothing to put beside the map
  const beside = indoor;
  const npcCards = (list: Npc[]) => list.map((npc) => <NpcCard key={npc.name} npc={npc} onSell={setVendor} onTalk={npc.dialogue ? talk : setSailor} />);

  return (
    <GameLayout>
      <div className="page-content map-page">
        {error && <p className="error-text" role="alert">{error}</p>}
        <div className={`map-grid ${indoor ? "indoor" : ""} ${beside ? "" : "alone"}`}>
          <div className="map-left">
            {indoor
              ? <div className="indoor-picture">{map.town_image
                  ? <img className="pixel" src={assetUrl(map.town_image)} alt="" /> : <Building2 size={96} />}<div className="map-head"><TitleCard map={map} /><PinnedQuests onOpen={setQuestId} /></div><div className="town-controls">{routeList}</div>{actions}</div>
              : <TownMap image={map.grid?.water?.over ?? map.town_image}
                         sea={map.grid?.water ? { image: map.grid.water.animation, tile: map.grid.water.tile / map.grid.width } : undefined}
                         places={places} isSelected={isSelected} onPlace={onPlace} focus={focus} recenter={woke} detail={map.grid ? map.grid.width / 1200 : 1} below={routeList}
                         corner={<>
                           <div className="map-head" onPointerDown={(event) => event.stopPropagation()}>
                             <TitleCard map={map} />
                             {map.grid?.minimap && <MiniMap grid={map.grid} walker={walker} />}
                             <PinnedQuests onOpen={setQuestId} />
                           </div>
                           {actions}
                         </>}
                         onTap={map.grid ? onTap : undefined}>
                  {map.grid ? (rect) => (
                    <MapWalkLayer grid={map.grid!} rect={rect} walker={walker} character={character!} npcs={map.npcs}
                                  hunting={{ monsters: map.monsters, spots, selected: spotId, armed: character!.armed,
                                             onSelect: setSpotId, onHunt: hunt }} clicked={clicked} portals={portals} onPortal={goTo}
                                  onNpc={visit} />
                  ) : undefined}
                </TownMap>}
          </div>
          {beside && <div className="map-right">
            {/* outdoors the NPCs are on the map itself; a building shows only its picture, so they are listed */}
            {indoor && (
              <Window title="In the area" icon={Compass} bodyClassName="area-body">
                {map.npcs.length
                  ? <div className="cards cols-3">{npcCards(map.npcs)}</div>
                  : <span className="muted">No one around</span>}
              </Window>
            )}
          </div>}
        </div>
      </div>
      {result && <BattleResultDialog result={result} onClose={() => setResult(null)} />}
      {showMonsters && (
        <Dialog onClose={monsterDetails ? undefined : () => setShowMonsters(false)} title="Monsters of this map"
                actions={<Button kind="secondary" onClick={() => setShowMonsters(false)}>CLOSE</Button>}>
          <div className="monster-list">
            {map.monsters.map((monster) => (
              <div key={monster.name} className="monster-row">
                <PawPrint size={16} aria-hidden />
                <strong>{monster.name}</strong><span className="muted">{monster.spawn_rate}%</span>
                <button type="button" className="icon-btn monster-details" title="Details" aria-label={`Details of ${monster.name}`}
                        onClick={() => setMonsterDetails(monster)}>
                  <Info size={18} />
                </button>
              </div>
            ))}
          </div>
        </Dialog>
      )}
      {monsterDetails && <MonsterDetailsDialog monster={monsterDetails} onClose={() => setMonsterDetails(null)} />}
      {vendor && <TradeDialog vendor={vendor} character={character!} onClose={() => setVendor(null)}
                              onSold={(updated) => { update(updated); setVendor(null); }} />}
      {quest && <QuestDialog quest={quest} onClose={() => setQuestId("")} />}
      {dialogue && <NpcDialogue characterId={characterId} dialogue={dialogue} onClose={() => setDialogue(null)}
                                offer={offer} />}
      <div className={`sleep-fade ${asleep ? "on" : ""}`} aria-hidden />
      {sailor && <PortDialog sailor={sailor} character={character!} onClose={() => setSailor(null)}
                             onSailed={(updated) => { update(updated); setSailor(null); navigate(`/map/${updated.current_map_id}`, { replace: true }); }} />}
    </GameLayout>
  );
}

function MapLoader() {
  const { mapId = "" } = useParams();
  const { character, select, update } = useSession();
  const characterId = character!.id;
  const navigate = useNavigate();
  const { key } = useLocation();
  const navigationType = useNavigationType();
  const [map, setMap] = useState<GameMap | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setMap(null);
    setMissing(false);
    const load = async () => {
      // only the server says where the character is: the address bar never moves it
      const fresh = await characters.get(characterId);
      if (controller.signal.aborted) return;
      if (fresh.current_map_id !== mapId) {
        // the browser's Back inside the game shows the current map; a typed or changed address logs the character off
        if (navigationType === "POP" && key !== "default") {
          update(fresh);
          navigate(`/map/${fresh.current_map_id}`, { replace: true });
        } else {
          select(null);   // RequireCharacter then shows the character selection
        }
        return;
      }
      update(fresh);
      const loaded = await maps.get(mapId, controller.signal);
      if (!controller.signal.aborted) setMap(loaded);
    };
    load().catch((e) => {
      if (!(e instanceof DOMException)) setMissing(true);
    });
    return () => controller.abort();
  }, [mapId]); // eslint-disable-line react-hooks/exhaustive-deps

  if (missing) return <Centered><p>Map '{mapId}' not found</p></Centered>;
  if (!map) return <Centered><Spinner /></Centered>;
  return <MapScreen key={map.id} map={map} />;
}

export default function MapPage() {
  return <RequireCharacter><MapLoader /></RequireCharacter>;
}

