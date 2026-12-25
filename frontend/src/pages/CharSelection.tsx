import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { characters as api } from "../api/endpoints";
import { CenterLayout } from "../components/Layout";
import { JobSprite } from "../components/SheetSprite";
import { Button, Dialog, Spinner } from "../components/ui";
import { useSession } from "../state/session";
import type { Character } from "../types";

const SLOT_COUNT = 6;

export default function CharSelection() {
  const navigate = useNavigate();
  const { select } = useSession();
  const [list, setList] = useState<Character[] | null>(null);
  const [selected, setSelected] = useState(0);
  const [error, setError] = useState("");
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    api.list().then(setList).catch(() => {
      setError("Could not reach the server. Wait a moment and reload.");
      setList([]);
    });
  }, []);

  if (list === null) return <CenterLayout><Spinner /></CenterLayout>;

  const slots: (Character | null)[] = [...list, ...Array(Math.max(0, SLOT_COUNT - list.length)).fill(null)];
  const current = slots[selected] ?? null;

  const start = () => {
    if (!current) return;
    select(current);
    navigate("/profile");
  };

  const remove = async () => {
    if (!current) return;
    setConfirming(false);
    try {
      await api.remove(current.id);
      const remaining = list.filter((c) => c.id !== current.id);
      setList(remaining);
      setSelected(Math.max(0, Math.min(selected, remaining.length - 1)));
    } catch {
      setError("Could not delete the character.");
    }
  };

  return (
    <CenterLayout>
      <h1 className="page-title">Character Selection</h1>
      {error && <p className="error-text">{error}</p>}
      <div className="selection">
        <div className="slots">
          {slots.map((character, index) => (
            <button key={index} className={`slot ${selected === index ? "selected" : ""}`} onClick={() => setSelected(index)}>
              {character ? (
                <>
                  <JobSprite sheet={character.sheet} height={133} />
                  <strong>{character.name}</strong>
                  <span>{character.job}</span>
                  <span>Level: {character.level}</span>
                </>
              ) : <em>Empty</em>}
            </button>
          ))}
        </div>
        <div className="selection-side">
          <div className="info-panel">HP: {current ? `${current.hp}/${current.max_hp}` : "0/0"}</div>
          <div className="row">
            <Button kind="secondary" onClick={() => navigate("/characters/new")}>CREATE CHARACTER</Button>
            <Button kind="alert" disabled={!current} onClick={() => setConfirming(true)}>DELETE CHARACTER</Button>
          </div>
          <Button disabled={!current} onClick={start} style={{ fontSize: 15 }}>START GAME</Button>
        </div>
      </div>
      {confirming && current && (
        <Dialog title="Delete character" onClose={() => setConfirming(false)}
                actions={<>
                  <Button kind="secondary" onClick={() => setConfirming(false)}>CANCEL</Button>
                  <Button kind="alert" onClick={remove}>DELETE</Button>
                </>}>
          Are you sure you want to delete {current.name}? This cannot be undone.
        </Dialog>
      )}
    </CenterLayout>
  );
}
