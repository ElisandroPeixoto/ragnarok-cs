import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { Menu, PanelLeftClose } from "lucide-react";
import { assetUrl } from "../lib/format";

const ITEMS: { icon: string; label: string; to?: string; mobile?: boolean }[] = [
  { icon: "profile", label: "Profile", to: "/profile" },
  { icon: "quests", label: "Quests" },
  { icon: "inventory", label: "Inventory", to: "/inventory" },
  { icon: "map", label: "World Map" },
  { icon: "instances", label: "Instances" },
  { icon: "wiki", label: "Wiki" },
  { icon: "change_char", label: "Change Character", to: "/characters" },
];

function Sidebar({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  const navigate = useNavigate();
  return (
    <>
      <nav className={`sidebar ${collapsed ? "collapsed" : ""}`} aria-label="Main">
        <button className="sidebar-toggle" onClick={onToggle} aria-label={collapsed ? "Expand menu" : "Collapse menu"}>
          {collapsed ? <Menu size={22} /> : <PanelLeftClose size={22} />}
        </button>
        <img className="sidebar-logo" src={assetUrl("Icon.png")} alt="Ragnarok Chaos Saga" />
        {ITEMS.map((item) => {
          const content = (<><img src={assetUrl(`icons/${item.icon}.png`)} width={23} height={26} alt="" />
            {!collapsed && <span>{item.label}</span>}</>);
          return item.to ? (
            <NavLink key={item.label} to={item.to} className="side-item" title={item.label}>{content}</NavLink>
          ) : (
            <button key={item.label} className="side-item disabled" title={`${item.label} (coming soon)`} disabled>{content}</button>
          );
        })}
      </nav>
      {/* phones: the same menu as a bar at the bottom of the screen */}
      <nav className="tabbar" aria-label="Main">
        {ITEMS.map((item) => (
          <button key={item.label} className={`tab-item ${item.to ? "" : "disabled"}`} disabled={!item.to}
                  title={item.to ? item.label : `${item.label} (coming soon)`} onClick={() => item.to && navigate(item.to)}>
            <img src={assetUrl(`icons/${item.icon}.png`)} width={23} height={26} alt="" />
            <span>{item.label === "Change Character" ? "Characters" : item.label}</span>
          </button>
        ))}
      </nav>
    </>
  );
}

/** The game's frame: the menu (a side bar, or a bottom bar on phones) and the page's content over a faded picture. */
export function GameLayout({ children, background, bare = false, className = "" }: {
  children: ReactNode; background?: string | null; bare?: boolean; className?: string;
}) {
  const [collapsed, setCollapsed] = useState(true);
  return (
    <div className={`game-layout ${className}`}>
      {background && <div className="faded-bg" style={{ backgroundImage: `url(${assetUrl(background)})` }} />}
      {!bare && <Sidebar collapsed={collapsed} onToggle={() => setCollapsed(!collapsed)} />}
      <main className="game-main">{children}</main>
    </div>
  );
}

/** Title-style pages (start, character selection and creation): centered content over the faded background. */
export function CenterLayout({ children }: { children: ReactNode }) {
  return (
    <div className="center-layout">
      <div className="faded-bg" style={{ backgroundImage: `url(${assetUrl("background.png")})` }} />
      <div className="center-content">{children}</div>
    </div>
  );
}
