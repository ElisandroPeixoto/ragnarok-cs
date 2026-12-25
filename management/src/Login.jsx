import { useEffect, useState } from "react";
import App from "./App.jsx";
import { session } from "./api.js";
import Window from "./components/Window.jsx";
import { GearIcon } from "./components/Icons.jsx";

// Shows the panel only after the password; any refused request later brings this screen back.
export default function Login() {
  const [signedIn, setSignedIn] = useState(session.hasPassword);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    session.onUnauthorized(() => setSignedIn(false));
  }, []);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await session.signIn(password);
      setPassword("");
      setSignedIn(true);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  function signOut() {
    session.signOut();
    setSignedIn(false);
  }

  if (signedIn) return <App onSignOut={signOut} />;
  return (
    <div className="login">
      <Window icon={<GearIcon />} title="Game Management" subtitle="Ragnarok Chaos Saga">
        <form onSubmit={submit}>
          <label htmlFor="password">Password</label>
          <input id="password" type="password" value={password} autoFocus autoComplete="current-password"
                 onChange={(event) => setPassword(event.target.value)} />
          {error && <p className="note warning" role="alert">{error}</p>}
          <button type="submit" className="button primary" disabled={busy || !password}>
            {busy ? "Checking…" : "Sign in"}
          </button>
        </form>
      </Window>
    </div>
  );
}
