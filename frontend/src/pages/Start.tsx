import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CenterLayout } from "../components/Layout";
import { Button } from "../components/ui";
import { assetUrl } from "../lib/format";

export default function Start() {
  const navigate = useNavigate();
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const id = setTimeout(() => setVisible(true), 100);
    return () => clearTimeout(id);
  }, []);
  return (
    <CenterLayout>
      <img className={`logo ${visible ? "visible" : ""}`} src={assetUrl("Logo_bg.png")} alt="Ragnarok Chaos Saga" />
      <Button onClick={() => navigate("/characters")} style={{ fontSize: 16 }}>Start Adventure</Button>
      <p className="disclaimer">FAN-MADE. NOT AFFILIATED WITH GRAVITY.CO</p>
      <small className="muted">Version {__APP_VERSION__}</small>
    </CenterLayout>
  );
}
