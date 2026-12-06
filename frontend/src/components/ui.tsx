import { useEffect, type CSSProperties, type ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { assetUrl, formatZeny } from "../lib/format";

/** Ragnarok window: navy frame, glossy title bar and a pale blue body. */
export function Window({ title, icon: Icon, action, subtitle, children, className = "", bodyClassName = "", style }: {
  title?: ReactNode; icon?: LucideIcon; action?: ReactNode; subtitle?: ReactNode; children?: ReactNode;
  className?: string; bodyClassName?: string; style?: CSSProperties;
}) {
  return (
    <section className={`ro-window ${className}`} style={style}>
      {title !== undefined && (
        <header className="ro-title">
          <div className="ro-title-text">
            <h2>{Icon && <Icon size={18} aria-hidden />}{title}</h2>
            {subtitle}
          </div>
          {action}
        </header>
      )}
      <div className={`ro-body ${bodyClassName}`}>{children}</div>
    </section>
  );
}

export function Button({ kind = "primary", className = "", ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  kind?: "primary" | "secondary" | "alert" | "gold" | "bevel";
}) {
  return <button type="button" className={`btn btn-${kind} ${className}`} {...props} />;
}

export function Dialog({ title, children, actions, onClose, wide = false }: {
  title?: ReactNode; children: ReactNode; actions?: ReactNode; onClose?: () => void; wide?: boolean;
}) {
  useEffect(() => {
    if (!onClose) return;
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="overlay" role="dialog" aria-modal="true" onMouseDown={(e) => e.target === e.currentTarget && onClose?.()}>
      <div className={`dialog ${wide ? "dialog-wide" : ""}`}>
        {title && <h3 className="dialog-title">{title}</h3>}
        <div className="dialog-body">{children}</div>
        {actions && <div className="dialog-actions">{actions}</div>}
      </div>
    </div>
  );
}

export function StatusBar({ label, value, max, color, text }: {
  label: string; value: number; max: number; color: string; text?: string;
}) {
  const ratio = max ? Math.min(value / max, 1) : 0;
  return (
    <div className="status-bar">
      <div className="status-bar-row"><span>{label}</span><span>{text ?? `${value}/${max}`}</span></div>
      <div className="bar"><div className="bar-fill" style={{ width: `${ratio * 100}%`, background: color }} /></div>
    </div>
  );
}

export function ZenyAmount({ zeny }: { zeny: number }) {
  return (
    <span className="zeny">
      <img src={assetUrl("icons/zeny.png")} width={23} height={26} alt="" />
      {formatZeny(zeny)}
    </span>
  );
}

export function ItemIcon({ icon, size }: { icon: string | null; size: number }) {
  return icon
    ? <img className="pixel" src={assetUrl(icon)} width={size} height={size} alt="" draggable={false}
           style={{ objectFit: "contain" }} />
    : <div style={{ width: size, height: size }} className="item-placeholder" />;
}

export function Spinner() {
  return <div className="spinner" role="status" aria-label="Loading" />;
}

export function Centered({ children }: { children: ReactNode }) {
  return <div className="centered">{children}</div>;
}
