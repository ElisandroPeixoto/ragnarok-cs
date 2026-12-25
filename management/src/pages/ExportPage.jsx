import { useState } from "react";
import Window, { Section } from "../components/Window.jsx";
import { ExportIcon } from "../components/Icons.jsx";
import { api } from "../api.js";

// Export: builds a new seed_data.py from the data now in the database (after the edits made in this panel), to
// copy or download and then replace backend/seed_data.py with. Nothing is written to the game's files from here.
export default function ExportPage({ notify }) {
  const [code, setCode] = useState("");
  const [loading, setLoading] = useState(false);

  async function generate() {
    setLoading(true);
    try {
      setCode(await api.exportSeed());
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      notify("Copied to the clipboard.");
    } catch {
      notify("Could not copy: select the text and copy it by hand.", "error");
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([code], { type: "text/x-python" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "seed_data.py";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <Window icon={<ExportIcon />} title="Export seed" subtitle="seed_data.py from the current data">
      <Section>
        <p className="note">
          Builds a new <code>seed_data.py</code> with what the game has now: skills, classes, items, monsters (with
          their drops and drop rates) and maps (images, places, routes with their travel time, NPCs and monster
          spawns). The rest of the file, the code that fills the database, stays as it is in the current file.
        </p>
        <p className="note warning">
          Comments written inside the data tables are not kept. Nothing is changed in the game: to use the result,
          replace <code>backend/seed_data.py</code> with it (keep a copy of the old file) and run the seed.
        </p>
        <div className="add-row">
          <button type="button" className="button primary" disabled={loading} onClick={generate}>
            {loading ? "Generating…" : code ? "Generate again" : "Generate"}
          </button>
          <button type="button" className="button" disabled={!code} onClick={copy}>Copy</button>
          <button type="button" className="button" disabled={!code} onClick={download}>Download seed_data.py</button>
        </div>
      </Section>
      {code && (
        <Section title={`Preview (${code.split("\n").length} lines)`}>
          <textarea className="code-preview" readOnly value={code} spellCheck={false} />
        </Section>
      )}
    </Window>
  );
}
