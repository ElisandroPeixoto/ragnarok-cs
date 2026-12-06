import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { characters } from "../api/endpoints";
import type { BattleResult, Character } from "../types";

// The selected character survives a page reload (only its id is stored; the data always comes from the backend).
const KEY = "rcs_character_id";

interface Session {
  character: Character | null;
  /** false while the stored character is being loaded */
  ready: boolean;
  select: (character: Character | null) => void;
  /** replaces the character with a newer copy from the backend (after a sale, a battle, a trip...) */
  update: (character: Character) => void;
  /** the result of the last battle: the map shows it once */
  setResult: (result: BattleResult | null) => void;
  takeResult: () => BattleResult | null;
}

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [character, setCharacter] = useState<Character | null>(null);
  const [ready, setReady] = useState(false);
  const result = useRef<BattleResult | null>(null);

  useEffect(() => {
    const stored = Number(localStorage.getItem(KEY));
    if (!stored) {
      setReady(true);
      return;
    }
    characters.get(stored)
      .then(setCharacter)
      .catch(() => localStorage.removeItem(KEY))
      .finally(() => setReady(true));
  }, []);

  const select = useCallback((next: Character | null) => {
    if (next) localStorage.setItem(KEY, String(next.id));
    else localStorage.removeItem(KEY);
    setCharacter(next);
  }, []);

  const value = useMemo<Session>(() => ({
    character,
    ready,
    select,
    update: setCharacter,
    setResult: (next) => {
      result.current = next;
    },
    takeResult: () => {
      const current = result.current;
      result.current = null;
      return current;
    },
  }), [character, ready, select]);

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) throw new Error("useSession outside SessionProvider");
  return session;
}
