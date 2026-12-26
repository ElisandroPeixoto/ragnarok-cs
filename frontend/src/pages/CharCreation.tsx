import { useEffect, useState, type FormEvent } from "react";
import { ChevronLeft, ChevronRight, RotateCcw, RotateCw } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { characters, game } from "../api/endpoints";
import { ApiError } from "../api/client";
import { CenterLayout } from "../components/Layout";
import { HeadAvatar, JobSprite } from "../components/SheetSprite";
import { Button, Spinner } from "../components/ui";
import { loadSheet } from "../lib/sheets";
import type { Appearance, Gender } from "../types";

const GENDER_LABELS: Record<Gender, string> = { male: "Male", female: "Female" };

// The angles the sheets have, going around the character. Only the front has a standing pose; the others show the
// first frame of the walk, which is the character at rest seen from that side.
const ANGLES = ["stand_s", "walk_se", "walk_ne", "walk_nw", "walk_sw"];

export default function CharCreation() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [appearance, setAppearance] = useState<Appearance | null>(null);
  const [gender, setGender] = useState<Gender>("male");
  const [index, setIndex] = useState(0);
  const [angle, setAngle] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    game.appearance().then(setAppearance).catch(() => setError("Could not reach the server. Wait a moment and reload."));
  }, []);

  const hairs = appearance?.genders.find((entry) => entry.id === gender)?.hairs ?? [];
  const current = hairs[Math.min(index, hairs.length - 1)];
  const step = (delta: number) => setIndex((value) => (value + delta + hairs.length) % hairs.length);

  const turn = (delta: number) => setAngle((value) => (value + delta + ANGLES.length) % ANGLES.length);

  // the neighbours are made ready ahead, so the arrows change the picture at once
  useEffect(() => {
    if (!hairs.length) return;
    for (const delta of [1, -1]) loadSheet(hairs[(index + delta + hairs.length) % hairs.length].sheet);
  }, [appearance, gender, index]); // eslint-disable-line react-hooks/exhaustive-deps

  const create = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return setError("Type a name for your character.");
    if (!current) return;
    setError("");
    setBusy(true);
    try {
      const created = await characters.create(name.trim(), gender, current.hair);
      // an id used before may have left a place on the map in this browser
      localStorage.removeItem(`rcs_map_pos_${created.id}`);
      navigate("/characters");
    } catch (e) {
      setError(e instanceof ApiError && e.status > 0
        ? `The server refused it (${e.status}). Try again.`
        : "Could not reach the server. Wait a moment and try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <CenterLayout>
      <h1 className="page-title">Character Creation</h1>
      <form className="creation" onSubmit={create}>
        <div className="turntable">
          <button type="button" aria-label="Rotate left" title="Rotate left" disabled={!current} onClick={() => turn(-1)}>
            <RotateCcw size={18} />
          </button>
          <div className="preview">
            {current ? <JobSprite sheet={current.sheet} height={140} clip={ANGLES[angle]} still={angle > 0} /> : <Spinner />}
          </div>
          <button type="button" aria-label="Rotate right" title="Rotate right" disabled={!current} onClick={() => turn(1)}>
            <RotateCw size={18} />
          </button>
        </div>

        <div className="segmented" role="group" aria-label="Gender">
          {(appearance?.genders ?? []).map((entry) => (
            <button key={entry.id} type="button" aria-pressed={gender === entry.id}
                    onClick={() => setGender(entry.id)}>{GENDER_LABELS[entry.id]}</button>
          ))}
        </div>

        <div className="hair-picker" role="group" aria-label="Head">
          <button type="button" aria-label="Previous head" disabled={!current} onClick={() => step(-1)}><ChevronLeft size={20} /></button>
          <HeadAvatar head={current?.head} className="hair-face" />
          <button type="button" aria-label="Next head" disabled={!current} onClick={() => step(1)}><ChevronRight size={20} /></button>
        </div>
        <label htmlFor="name">Name:</label>
        <input id="name" value={name} maxLength={24} autoFocus autoComplete="off"
               onChange={(e) => setName(e.target.value)} />
        <p className="error-text" role="alert">{error}</p>
        <div className="row">
          <Button kind="secondary" type="submit" disabled={busy || !current} style={{ width: 140, height: 44 }}>
            {busy ? "..." : "Create"}
          </Button>
          <Button onClick={() => navigate("/characters")} style={{ width: 140, height: 44 }}>Back</Button>
        </div>
      </form>
    </CenterLayout>
  );
}
