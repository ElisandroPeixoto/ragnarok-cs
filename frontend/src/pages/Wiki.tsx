import { useEffect, useState } from "react";
import { BookOpen } from "lucide-react";
import { ApiError } from "../api/client";
import { game } from "../api/endpoints";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { JobSprite } from "../components/SheetSprite";
import { Spinner, Window } from "../components/ui";
import { assetUrl } from "../lib/format";
import type { WikiClass } from "../types";

/** The classes: choosing one shows its text, a male and a female of it and its skills */
function Classes() {
  const [classes, setClasses] = useState<WikiClass[] | null>(null);
  const [chosen, setChosen] = useState("Novice");
  const [error, setError] = useState("");

  useEffect(() => {
    game.wiki()
      .then((wiki) => setClasses(wiki.classes))
      .catch((e) => setError(e instanceof ApiError ? e.detail : "Could not load the Wiki."));
  }, []);

  const shown = classes?.find((each) => each.name === chosen);
  return (
    <Window title="Wiki" icon={BookOpen} subtitle={<span className="muted">Classes</span>}>
      {error && <p className="error-text" role="alert">{error}</p>}
      {!classes && !error && <Spinner />}
      {classes && (
        <div className="wiki-tabs" role="tablist" aria-label="Classes">
          {classes.map((each) => (
            <button key={each.name} type="button" role="tab" aria-selected={each.name === chosen}
                    onClick={() => setChosen(each.name)}>{each.name}</button>
          ))}
        </div>
      )}
      {shown && (
        <article className="wiki-class" key={shown.name}>
          <h3>{shown.name}</h3>
          <p>{shown.description}</p>
          <div className="wiki-characters">
            {shown.characters.map((each) => (
              <figure key={each.gender}>
                <div className="wiki-sprite"><JobSprite sheet={each.sheet} height={150} /></div>
                <figcaption className="muted">{each.gender === "male" ? "Male" : "Female"}</figcaption>
              </figure>
            ))}
          </div>
          <h4>Skills</h4>
          <ul className="wiki-skills">
            {shown.skills.map((skill) => (
              <li key={skill.name}>
                <img src={assetUrl(skill.icon)} alt="" />
                <div>
                  <strong>{skill.name}</strong>
                  <small className="muted">
                    {skill.passive ? "Passive" : `${skill.ap_cost} AP · ${skill.range ? `Range ${skill.range}` : "Self"}`}
                  </small>
                  <p>{skill.description}</p>
                </div>
              </li>
            ))}
          </ul>
          {shown.name !== "Novice" && shown.skills.length === 1 && (
            <p className="muted">This class's own skills are not available yet.</p>
          )}
        </article>
      )}
    </Window>
  );
}

export default function Wiki() {
  return (
    <RequireCharacter>
      <GameLayout><div className="page-content wiki-page"><Classes /></div></GameLayout>
    </RequireCharacter>
  );
}
