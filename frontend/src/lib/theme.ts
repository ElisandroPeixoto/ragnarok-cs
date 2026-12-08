import { useState } from "react";

export type Theme = "light" | "dark";

// the same key is read by the inline script in index.html, which applies the theme before the first paint
const KEY = "rcs_theme";
const BROWSER_BAR = { light: "#ffffff", dark: "#0e111a" };

/** The current theme and a function that switches it. */
export function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState<Theme>(() => (document.documentElement.dataset.theme === "dark" ? "dark" : "light"));
  const toggle = () => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", BROWSER_BAR[next]);
    localStorage.setItem(KEY, next);
    setTheme(next);
  };
  return [theme, toggle];
}
