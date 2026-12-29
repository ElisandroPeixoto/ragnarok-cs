import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Centered, Spinner } from "./components/ui";
import { Music } from "./lib/music";
import Start from "./pages/Start";

// the heavier screens load when they are first opened
const CharSelection = lazy(() => import("./pages/CharSelection"));
const CharCreation = lazy(() => import("./pages/CharCreation"));
const Profile = lazy(() => import("./pages/Profile"));
const Party = lazy(() => import("./pages/Party"));
const Quests = lazy(() => import("./pages/Quests"));
const Wiki = lazy(() => import("./pages/Wiki"));
const Skills = lazy(() => import("./pages/Skills"));
const Inventory = lazy(() => import("./pages/Inventory"));
const BattleHistory = lazy(() => import("./pages/BattleHistory"));
const MapPage = lazy(() => import("./pages/MapPage"));
const BattlePage = lazy(() => import("./pages/battle/BattlePage"));

export default function App() {
  return (
    <Suspense fallback={<Centered><Spinner /></Centered>}>
      <Music />
      <Routes>
        <Route path="/" element={<Start />} />
        <Route path="/characters" element={<CharSelection />} />
        <Route path="/characters/new" element={<CharCreation />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/party" element={<Party />} />
        <Route path="/quests" element={<Quests />} />
        <Route path="/wiki" element={<Wiki />} />
        <Route path="/skills" element={<Skills />} />
        <Route path="/inventory" element={<Inventory />} />
        <Route path="/battles" element={<BattleHistory />} />
        <Route path="/map/:mapId" element={<MapPage />} />
        <Route path="/battle/:battleId" element={<BattlePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
