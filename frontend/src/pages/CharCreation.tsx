import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { characters } from "../api/endpoints";
import { ApiError } from "../api/client";
import { CenterLayout } from "../components/Layout";
import { JobSprite } from "../components/SheetSprite";
import { Button } from "../components/ui";

export default function CharCreation() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return setError("Type a name for your character.");
    setError("");
    setBusy(true);
    try {
      await characters.create(name.trim());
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
        <div className="preview"><JobSprite sheet="novice" height={133} /></div>
        <label htmlFor="name">Name:</label>
        <input id="name" value={name} maxLength={24} autoFocus autoComplete="off"
               onChange={(e) => setName(e.target.value)} />
        <p className="error-text" role="alert">{error}</p>
        <div className="row">
          <Button kind="secondary" type="submit" disabled={busy} style={{ width: 140, height: 44 }}>
            {busy ? "..." : "Create"}
          </Button>
          <Button onClick={() => navigate("/characters")} style={{ width: 140, height: 44 }}>Back</Button>
        </div>
      </form>
    </CenterLayout>
  );
}
