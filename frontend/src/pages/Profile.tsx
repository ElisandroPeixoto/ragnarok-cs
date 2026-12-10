import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MapPin, User } from "lucide-react";
import { maps } from "../api/endpoints";
import { GameLayout } from "../components/Layout";
import { JobSprite, SIT_CLIP, STAND_CLIP } from "../components/SheetSprite";
import { Button, StatusBar, Window } from "../components/ui";
import { assetUrl } from "../lib/format";
import { useSession } from "../state/session";
import { AttributesPanel, SkillsPanel, StatusPanel } from "../components/ProfilePanels";
import { RequireCharacter } from "../components/RequireCharacter";

function ProfileContent() {
  const { character } = useSession();
  const navigate = useNavigate();
  const [thumbnail, setThumbnail] = useState<string | null>(null);

  useEffect(() => {
    if (!character) return;
    const controller = new AbortController();
    maps.get(character.current_map_id, controller.signal).then((m) => setThumbnail(m.town_image)).catch(() => {});
    return () => controller.abort();
  }, [character?.current_map_id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!character) return null;
  return (
    <GameLayout>
      <div className="page-content">
        <div className="profile-grid">
          <Window title="Character" icon={User} className="profile-character" bodyClassName="center-col">
            <JobSprite sheet={character.sheet} height={190} clip={character.sitting ? SIT_CLIP : STAND_CLIP} />
            <h3 className="char-name">{character.name}</h3>
            <div>{character.job}</div>
            <div className="muted-block">
              <div>Level: {character.level}</div>
              <div>Job: {character.job}</div>
            </div>
            <StatusBar label="HP" value={character.hp} max={character.max_hp} color="var(--hp)" />
            {character.exp_needed
              ? <StatusBar label="EXP" value={character.exp_progress} max={character.exp_needed} color="var(--exp)"
                           text={`${character.exp}/${character.exp_next_level}`} />
              : <StatusBar label="EXP" value={1} max={1} color="var(--exp)" text="MAX" />}
          </Window>
          <div className="profile-right">
            <Window title="Current Place" icon={MapPin} bodyClassName="place-row">
              <div className="thumb" style={thumbnail ? { backgroundImage: `url(${assetUrl(thumbnail)})` } : undefined} />
              <div className="place-name"><small>Current Place:</small><strong>{character.current_map}</strong></div>
              <Button onClick={() => navigate(`/map/${character.current_map_id}`)} style={{ width: 110 }}>Enter</Button>
            </Window>
            <div className="two-col">
              <AttributesPanel character={character} />
              <StatusPanel character={character} />
            </div>
          </div>
        </div>
        <SkillsPanel key={character.id} character={character} />
      </div>
    </GameLayout>
  );
}

export default function Profile() {
  return <RequireCharacter><ProfileContent /></RequireCharacter>;
}
