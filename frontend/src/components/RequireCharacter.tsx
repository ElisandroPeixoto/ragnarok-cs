import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { Centered, Spinner } from "./ui";
import { useSession } from "../state/session";

/** Pages that need a selected character: waits for the stored one to load, else goes to the selection. */
export function RequireCharacter({ children }: { children: ReactNode }) {
  const { character, ready } = useSession();
  if (!ready) return <Centered><Spinner /></Centered>;
  if (!character) return <Navigate to="/characters" replace />;
  return <>{children}</>;
}
