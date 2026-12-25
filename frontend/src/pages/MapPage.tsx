import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowUpRight, Compass, Building2, Info, PawPrint, Route as RouteIcon, ShieldCheck } from "lucide-react";
import { battles, characters, maps } from "../api/endpoints";
import { ApiError } from "../api/client";
import { GameLayout } from "../components/Layout";
import { MonsterSprite, SheetSprite, SIT_CLIP, STAND_CLIP, WALK_CLIP } from "../components/SheetSprite";
import { SitButton } from "../components/SitButton";
import { TownMap } from "../components/TownMap";
import { Button, Centered, Spinner, StatusBar, Window } from "../components/ui";
import { RequireCharacter } from "../components/RequireCharacter";
import { BattleResultDialog } from "../dialogs/BattleResultDialog";
import { MonsterDetailsDialog } from "../dialogs/MonsterDetailsDialog";
import { PortDialog } from "../dialogs/PortDialog";
import { TradeDialog } from "../dialogs/TradeDialog";
import { assetUrl } from "../lib/format";
import { buildRoutes, defaultAreaId, npcsHere, placeIcon, type Route } from "../lib/places";
import { useSession } from "../state/session";
import type { BattleResult, Character, GameMap, MapMonster, Npc, Place } from "../types";

function ZoneTag({ zone }: { zone: string }) {
  // only safe zones are labeled: any other zone shows nothing
  return zone === "safe" ? <span className="zone-tag"><ShieldCheck size={14} /> Safe Zone</span> : null;
}

function TitleCard({ map }: { map: GameMap }) {
  return (
    <header className="title-card">
      <div className="title-row">
        <h1>{map.name}</h1>
        {map.zone === "safe" && <span className="zone-pill"><ZoneTag zone={map.zone} /></span>}
      </div>
      {map.level_range && map.level_range !== "-" && <div>Recommended Level: {map.level_range}</div>}
      {map.parent_map && <div className="parent"><Building2 size={14} /> {map.parent_map.name}</div>}
    </header>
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
  } else if (npc.role === "sailor") {
    actions = <Button kind="bevel" onClick={() => onTalk(npc)}>Talk</Button>;
  } else {
    actions = <Button kind="bevel" disabled title="Coming soon">Talk</Button>;
  }
  return (
    <AreaCard picture={<img className="npc-sprite" data-npc={npc.name.toLowerCase().replace(/\s+/g, "-")} src={assetUrl(npc.image)} alt={npc.name} />} title={npc.name}
              subtitle={<p className="greeting">{npc.greeting}</p>} actions={actions} />
  );
}

function PlayerCard({ character, trip, onStop }: { character: Character; trip: { name: string } | null; onStop: () => void }) {
  const clip = trip ? WALK_CLIP : character.sitting ? SIT_CLIP : STAND_CLIP;
  return (
    <AreaCard
      picture={character.sheet
        ? <SheetSprite key={clip} sheet={character.sheet} clip={clip} height={106} width={70} scaleBy={STAND_CLIP} />
        : null}
      title={character.name}
      subtitle={<>
        <div className="muted-line">{character.job}{trip && <div>Walking to {trip.name}</div>}</div>
        <StatusBar label="HP" value={character.hp} max={character.max_hp} color="var(--hp)" />
      </>}
      actions={<>
        <SitButton disabled={!!trip} />
        <Button kind="bevel" disabled={!trip} onClick={onStop}>Stop</Button>
      </>} />
  );
}

function RouteCard({ route, selected, onSelect, onTravel, disabled }: {
  route: Route; selected: boolean; onSelect: () => void; onTravel: () => void; disabled: boolean;
}) {
  const Icon = placeIcon(route.icon);
  return (
    <div className={`route-card ${selected ? "selected" : ""}`} onClick={onSelect}>
      <div className="grow">
        <h3><Icon size={16} /> {route.name}</h3>
        <div className="route-tags">
          {route.levelRange && <span className="level">Lv {route.levelRange.replace(/ /g, "")}</span>}
          {route.zone && <ZoneTag zone={route.zone} />}
        </div>
        <small className="muted">{route.detail}</small>
      </div>
      {route.mapId && (
        <button className="go" title={`Go to ${route.name}`} disabled={disabled}
                onClick={(e) => { e.stopPropagation(); onTravel(); }}>
          <ArrowUpRight size={20} />
        </button>
      )}
    </div>
  );
}

function MapScreen({ map }: { map: GameMap }) {
  const navigate = useNavigate();
  const { character, update, pendingResult, setResult: setPendingResult } = useSession();
  const places = map.places;
  const areas = places.filter((place) => place.kind === "area");
  const routes = buildRoutes(map);
  const [areaId, setAreaId] = useState<number | null>(() => defaultAreaId(areas, map));
  const [routeKey, setRouteKey] = useState<string | number | null>(null);
  const [trip, setTrip] = useState<{ mapId: string; name: string } | null>(null);
  const [result, setResult] = useState<BattleResult | null>(() => pendingResult());
  useEffect(() => setPendingResult(null), []); // eslint-disable-line react-hooks/exhaustive-deps
  // the weapon may have been taken off or put on in the inventory since the character was loaded
  useEffect(() => {
    if (character) characters.get(character.id).then(update).catch(() => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [monsterDetails, setMonsterDetails] = useState<MapMonster | null>(null);
  const [vendor, setVendor] = useState<Npc | null>(null);
  const [sailor, setSailor] = useState<Npc | null>(null);
  const [error, setError] = useState("");
  const timer = useRef<number>();
  const tripRef = useRef(trip);
  tripRef.current = trip;

  const indoor = !!map.parent_map;
  const characterId = character!.id;

  const stopWalking = useCallback(() => {
    window.clearTimeout(timer.current);
    if (tripRef.current) characters.stopTravel(characterId).catch(() => {});
    setTrip(null);
  }, [characterId]);

  useEffect(() => () => { // leaving the screen also ends a trip
    window.clearTimeout(timer.current);
    if (tripRef.current) characters.stopTravel(characterId).catch(() => {});
  }, [characterId]);

  const travel = async (route: Route) => {
    if (trip || !route.mapId) return;
    setError("");
    try {
      const started = await characters.travel(characterId, route.mapId);
      if (started.arrived) {
        update(started.character);
        navigate(`/map/${route.mapId}`);
        return;
      }
      update(started.character);
      setTrip({ mapId: route.mapId, name: route.name });
      timer.current = window.setTimeout(async () => {
        try {
          const arrived = await characters.arrive(characterId);
          tripRef.current = null;
          update(arrived);
          navigate(`/map/${route.mapId}`);
        } catch (e) {
          setTrip(null);
          setError(e instanceof ApiError ? e.detail : "The trip failed.");
        }
      }, started.seconds * 1000);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not travel.");
    }
  };

  const hunt = async () => {
    setError("");
    try {
      const reply = await battles.start(characterId, map.id);
      update({ ...character!, sitting: false });   // the server stood the character up
      navigate(`/battle/${reply.state.id}`, { state: { reply } });
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not start the hunt.");
      characters.get(characterId).then(update).catch(() => {});
    }
  };

  const selectPlace = (place: Place) => (place.kind === "area" ? setAreaId(place.id) : setRouteKey(place.id));
  const isSelected = (place: Place) => (place.kind === "area" ? place.id === areaId : place.id === routeKey);

  const player = <PlayerCard key="player" character={character!} trip={trip} onStop={stopWalking} />;
  const npcCards = (list: Npc[]) => list.map((npc) => <NpcCard key={npc.name} npc={npc} onSell={setVendor} onTalk={setSailor} />);
  const visibleNpcs = indoor || !areas.length ? map.npcs : npcsHere(map, areaId);

  return (
    <GameLayout background={map.background_image}>
      <div className="page-content map-page">
        {error && <p className="error-text" role="alert">{error}</p>}
        <div className={`map-grid ${indoor ? "indoor" : ""}`}>
          <div className="map-left">
            <TitleCard map={map} />
            {indoor
              ? <div className="indoor-picture">{map.town_image
                  ? <img className="pixel" src={assetUrl(map.town_image)} alt="" /> : <Building2 size={96} />}</div>
              : <TownMap image={map.town_image} places={places} isSelected={isSelected} onPlace={selectPlace} />}
            {map.monsters.length > 0 && (
              <Window title="Monsters nearby" icon={PawPrint} className="monsters"
                      bodyClassName="monster-list"
                      action={<div className="hunt-action">
                        {!character!.armed && <span className="hunt-warning" role="status">No weapon equipped</span>}
                        <Button kind="gold" onClick={hunt} disabled={!character!.armed}>Hunt</Button>
                      </div>}>
                {map.monsters.map((monster) => (
                  <div key={monster.name} className="monster-card">
                    <MonsterSprite sheet={monster.sheet} width={51} height={64} />
                    <div className="monster-info"><strong>{monster.name}</strong><div>{monster.spawn_rate}%</div></div>
                    <button type="button" className="icon-btn monster-details" title="Details" aria-label={`Details of ${monster.name}`}
                            onClick={() => setMonsterDetails(monster)}>
                      <Info size={18} />
                    </button>
                  </div>
                ))}
              </Window>
            )}
          </div>
          <div className="map-right">
            <Window title="In the area" icon={Compass} bodyClassName="area-body">
              <div className={`cards ${indoor ? "cols-3" : ""}`}>{player}{indoor && npcCards(map.npcs)}</div>
              {!indoor && areas.length > 0 && (
                <div className="chips">
                  {areas.map((area) => {
                    const Icon = placeIcon(area.icon);
                    return (
                      <button key={area.id} className={`chip ${area.id === areaId ? "selected" : ""}`} onClick={() => setAreaId(area.id)}>
                        <Icon size={13} />{area.name}
                      </button>
                    );
                  })}
                </div>
              )}
              {!indoor && (visibleNpcs.length
                ? <div className="cards">{npcCards(visibleNpcs)}</div>
                : <span className="muted">No one around</span>)}
            </Window>
            <Window title="Routes" icon={RouteIcon} bodyClassName="routes">
              {routes.length
                ? routes.map((route) => (
                    <RouteCard key={route.key} route={route} selected={route.key === routeKey} disabled={!!trip}
                               onSelect={() => setRouteKey(route.key)} onTravel={() => travel(route)} />))
                : <span className="muted">No routes available</span>}
            </Window>
          </div>
        </div>
      </div>
      {result && <BattleResultDialog result={result} onClose={() => setResult(null)} />}
      {monsterDetails && <MonsterDetailsDialog monster={monsterDetails} onClose={() => setMonsterDetails(null)} />}
      {vendor && <TradeDialog vendor={vendor} character={character!} onClose={() => setVendor(null)}
                              onSold={(updated) => { update(updated); setVendor(null); }} />}
      {sailor && <PortDialog sailor={sailor} character={character!} onClose={() => setSailor(null)}
                             onSailed={(updated) => { update(updated); setSailor(null); navigate(`/map/${updated.current_map_id}`); }} />}
    </GameLayout>
  );
}

function MapLoader() {
  const { mapId = "" } = useParams();
  const [map, setMap] = useState<GameMap | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setMap(null);
    setMissing(false);
    maps.get(mapId, controller.signal).then(setMap).catch((e) => {
      if (!(e instanceof DOMException)) setMissing(true);
    });
    return () => controller.abort();
  }, [mapId]);

  if (missing) return <Centered><p>Map '{mapId}' not found</p></Centered>;
  if (!map) return <Centered><Spinner /></Centered>;
  return <MapScreen key={map.id} map={map} />;
}

export default function MapPage() {
  return <RequireCharacter><MapLoader /></RequireCharacter>;
}

