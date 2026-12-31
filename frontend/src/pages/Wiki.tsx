import { useEffect, useState } from "react";
import { BookOpen } from "lucide-react";
import { ApiError } from "../api/client";
import { game } from "../api/endpoints";
import { GameLayout } from "../components/Layout";
import { RequireCharacter } from "../components/RequireCharacter";
import { JobSprite } from "../components/SheetSprite";
import { Spinner, Window } from "../components/ui";
import { assetUrl } from "../lib/format";
import type { WikiClass, WikiQuest } from "../types";

/** The classes: choosing one shows its text, a male and a female of it and its skills */
function Classes({ classes }: { classes: WikiClass[] }) {
  const [chosen, setChosen] = useState("Novice");
  const shown = classes.find((each) => each.name === chosen);
  return (
    <>
      <div className="wiki-tabs" role="tablist" aria-label="Classes">
        {classes.map((each) => (
          <button key={each.name} type="button" role="tab" aria-selected={each.name === chosen}
                  onClick={() => setChosen(each.name)}>{each.name}</button>
        ))}
      </div>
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
    </>
  );
}

/** The quests, in the order they open: choosing one shows its walkthrough */
function QuestGuide({ quests }: { quests: WikiQuest[] }) {
  const [chosen, setChosen] = useState(quests[0]?.id);
  const shown = quests.find((each) => each.id === chosen);
  return (
    <>
      <div className="wiki-tabs" role="tablist" aria-label="Quests">
        {quests.map((each, index) => (
          <button key={each.id} type="button" role="tab" aria-selected={each.id === chosen}
                  onClick={() => setChosen(each.id)}>{index + 1}. {each.title}</button>
        ))}
      </div>
      {shown && (
        <article className="wiki-class wiki-quest" key={shown.id}>
          <h3>{shown.title}</h3>
          <p className="muted">
            Given by the {shown.giver}, at {shown.where}
            {shown.requires && <> · After completing {shown.requires}</>}
            {shown.exp > 0 && <> · Reward: {shown.exp} EXP</>}
          </p>
          <h4>Walkthrough</h4>
          <ol className="wiki-steps">
            {shown.steps.map((step) => (
              <li key={step.objective}>
                <strong>{step.objective}</strong>
                <small className="muted">{step.where}</small>
                <p>{step.description}</p>
                {step.goals.length > 0 && <ul>{step.goals.map((goal) => <li key={goal}>{goal}</li>)}</ul>}
              </li>
            ))}
          </ol>
        </article>
      )}
    </>
  );
}

/** The Wiki's sections, listed at its side. A new one is an entry here and its component below */
const SECTIONS = [["classes", "Classes"], ["quests", "Quests"]] as const;

function WikiContent() {
  const [wiki, setWiki] = useState<{ classes: WikiClass[]; quests: WikiQuest[] } | null>(null);
  const [section, setSection] = useState<(typeof SECTIONS)[number][0]>("classes");
  const [error, setError] = useState("");

  useEffect(() => {
    game.wiki()
      .then(setWiki)
      .catch((e) => setError(e instanceof ApiError ? e.detail : "Could not load the Wiki."));
  }, []);

  return (
    <Window title="Wiki" icon={BookOpen}
            subtitle={<span className="muted">{SECTIONS.find(([id]) => id === section)![1]}</span>}>
      <div className="wiki-layout">
        <nav className="wiki-side" aria-label="Wiki sections">
          {SECTIONS.map(([id, label]) => (
            <button key={id} type="button" aria-current={id === section ? "page" : undefined}
                    onClick={() => setSection(id)}>{label}</button>
          ))}
        </nav>
        <div className="wiki-body">
          {error && <p className="error-text" role="alert">{error}</p>}
          {!wiki && !error && <Spinner />}
          {wiki && section === "classes" && <Classes classes={wiki.classes} />}
          {wiki && section === "quests" && <QuestGuide quests={wiki.quests} />}
        </div>
      </div>
    </Window>
  );
}

export default function Wiki() {
  return (
    <RequireCharacter>
      <GameLayout><div className="page-content wiki-page"><WikiContent /></div></GameLayout>
    </RequireCharacter>
  );
}
