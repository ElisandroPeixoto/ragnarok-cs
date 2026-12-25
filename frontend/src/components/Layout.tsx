import { useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { assetUrl, formatZeny } from "../lib/format";
import { SettingsDialog } from "../dialogs/SettingsDialog";
import { useSession } from "../state/session";
import { MenuIcon, type MenuIconName } from "./MenuIcon";
import { HeadAvatar } from "./SheetSprite";
import { StatusBar } from "./ui";
import type { Character } from "../types";

interface Item { icon: MenuIconName; label: string; short?: string; to?: string }

// stands for the page of the map the character is on, filled in when the menu is drawn
const CURRENT_MAP = "/map";

const SECTIONS: { title: string; items: Item[] }[] = [
  { title: "Character", items: [
    { icon: "person", label: "Profile", to: "/profile" },
    { icon: "backpack", label: "Inventory", to: "/inventory" },
    { icon: "history", label: "Battle History", short: "Battles", to: "/battles" },
    { icon: "assignment", label: "Quests" },
  ] },
  { title: "World", items: [
    { icon: "locationOn", label: "Current Map", to: CURRENT_MAP },
    { icon: "map", label: "World Map" },
    { icon: "castle", label: "Instances" },
  ] },
  { title: "Game", items: [
    { icon: "menuBook", label: "Wiki" },
    { icon: "switchAccount", label: "Change Character", short: "Characters", to: "/characters" },
  ] },
];

const SIDEBAR_KEY = "rcs_sidebar";

function MenuEntry({ item, className, label }: { item: Item; className: string; label: string }) {
  const content = (<><MenuIcon name={item.icon} /><span className="menu-label">{label}</span></>);
  return item.to ? (
    <NavLink to={item.to} end className={className} title={item.label}>{content}</NavLink>
  ) : (
    <button className={`${className} disabled`} title={`${item.label} (coming soon)`} disabled>{content}</button>
  );
}

function SettingsButton({ className }: { className: string }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button className={className} onClick={() => setOpen(true)} title="Settings" aria-label="Settings">
        <MenuIcon name="settings" />
        <span className="menu-label">Settings</span>
      </button>
      {open && <SettingsDialog onClose={() => setOpen(false)} />}
    </>
  );
}

/** Who is playing: face, name, level, class, zeny and HP */
function CharacterCard({ character, className = "" }: { character: Character; className?: string }) {
  return (
    <div className={`side-character ${className}`}
         title={`${character.name} · HP ${character.hp}/${character.max_hp} · ${formatZeny(character.zeny)}`}>
      <HeadAvatar head={character.head} className="side-avatar" />
      <div className="side-who">
        <strong>{character.name}</strong>
        <small>Lv. {character.level} · {character.job}</small>
        <small className="side-zeny">
          <img src={assetUrl("icons/zeny.png")} width={11} height={12} alt="" />{formatZeny(character.zeny)}
        </small>
      </div>
      <StatusBar label="HP" value={character.hp} max={character.max_hp} color="var(--hp)" />
    </div>
  );
}

function Sidebar() {
  const { character } = useSession();
  const resolve = (item: Item): Item => item.to !== CURRENT_MAP ? item
    : { ...item, to: character ? `/map/${character.current_map_id}` : undefined };
  // open on wide screens until the player chooses otherwise; the choice is remembered
  const [collapsed, setCollapsed] = useState(() => {
    const stored = localStorage.getItem(SIDEBAR_KEY);
    return stored ? stored === "collapsed" : window.innerWidth < 1000;
  });
  const toggle = () => {
    localStorage.setItem(SIDEBAR_KEY, collapsed ? "open" : "collapsed");
    setCollapsed(!collapsed);
  };
  return (
    <>
      <nav className={`sidebar ${collapsed ? "collapsed" : ""}`} aria-label="Main">
        {character && <CharacterCard character={character} />}
        {SECTIONS.map((section) => (
          <div key={section.title} className="side-section">
            <h2 className="side-heading">{section.title}</h2>
            {section.items.map(resolve).map((item) => <MenuEntry key={item.label} item={item} className="side-item" label={item.label} />)}
          </div>
        ))}
        <div className="side-section side-footer">
          <SettingsButton className="side-item" />
          <button className="side-item" onClick={toggle} aria-label={collapsed ? "Expand menu" : "Collapse menu"}>
            <MenuIcon name={collapsed ? "menu" : "menuOpen"} />
            <span className="menu-label">Collapse menu</span>
          </button>
          <small className="side-version" title="Game version">v{__APP_VERSION__}</small>
        </div>
      </nav>
      {/* phones: the same menu as a bar at the bottom of the screen */}
      <nav className="tabbar" aria-label="Main">
        {SECTIONS.flatMap((section) => section.items).map(resolve).map((item) => (
          <MenuEntry key={item.label} item={item} className="tab-item" label={item.short ?? item.label} />
        ))}
        <SettingsButton className="tab-item" />
      </nav>
    </>
  );
}

/** The game's frame: the menu (a side bar, or a bottom bar on phones) and the page's content over a faded picture. */
export function GameLayout({ children, background, bare = false, className = "" }: {
  children: ReactNode; background?: string | null; bare?: boolean; className?: string;
}) {
  const { character } = useSession();
  return (
    <div className={`game-layout ${className}`}>
      {background && <div className="faded-bg" style={{ backgroundImage: `url(${assetUrl(background)})` }} />}
      {!bare && <Sidebar />}
      <main className="game-main">
        {/* phones have no sidebar: the character card opens the page instead */}
        {!bare && character && <CharacterCard character={character} className="top-character" />}
        {children}
      </main>
    </div>
  );
}

/** Title-style pages (start, character selection and creation): centered content over the faded background. */
export function CenterLayout({ children }: { children: ReactNode }) {
  return (
    <div className="center-layout">
      <div className="faded-bg" style={{ backgroundImage: `url(${assetUrl("background.png")})` }} />
      <SettingsButton className="theme-corner" />
      <div className="center-content">{children}</div>
    </div>
  );
}
