import { useEffect, useState } from "react";
import { ports } from "../api/endpoints";
import { ApiError } from "../api/client";
import { Button, Dialog, Spinner } from "../components/ui";
import { assetUrl, formatZeny } from "../lib/format";
import type { Character, Npc, Port } from "../types";

/** Pop up opened by talking to the Sailor: the destinations he sails to (the backend lists them with their fares). */
export function PortDialog({ sailor, character, onClose, onSailed }: {
  sailor: Npc; character: Character; onClose: () => void; onSailed: (character: Character) => void;
}) {
  const [port, setPort] = useState<Port | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    ports.get().then(setPort).catch(() => setError("Could not load the destinations."));
  }, []);

  const sail = async (destination: string) => {
    try {
      onSailed((await ports.sail(character.id, destination)).character);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Could not sail.");
    }
  };

  return (
    <Dialog title={`${sailor.name} - Where to?`} onClose={onClose} wide
            actions={<Button kind="secondary" onClick={onClose}>CLOSE</Button>}>
      <div className="port-head">
        <span className="muted">{sailor.greeting}</span>
        <span style={{ color: "var(--gold-text)" }}>Zeny: {formatZeny(character.zeny)}</span>
      </div>
      {error && <p className="error-text">{error}</p>}
      {!port ? <Spinner /> : (
        <div className="port-body">
          <img className="boat" src={assetUrl(port.boat_image)} alt="Boat" />
          <div className="destinations">
            {port.destinations.filter((destination) => destination.map_id !== character.current_map_id).map((destination) => {
              const canPay = character.zeny >= destination.cost;
              const enabled = destination.open && canPay;
              return (
                <div key={destination.name} className="destination">
                  <div>
                    <strong>{destination.name}</strong>
                    <div className="fare" style={{ color: canPay ? "var(--gold-text)" : "var(--defeat)" }}>
                      <img src={assetUrl("icons/zeny.png")} width={14} height={16} alt="" />{formatZeny(destination.cost)}
                    </div>
                  </div>
                  <Button disabled={!enabled} onClick={() => sail(destination.name)}
                          title={!destination.open ? "Coming soon" : canPay ? undefined : "Not enough zeny"}>SAIL</Button>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </Dialog>
  );
}
