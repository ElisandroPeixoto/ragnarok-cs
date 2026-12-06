import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The panel talks to the game's backend (port 8001) through Vite's proxy, so no CORS setup is needed:
// /api/v1/admin/* is the management API and /assets/* serves the game's images.
const BACKEND = process.env.RCS_BACKEND || "http://127.0.0.1:8001";

export default defineConfig(({ command }) => ({
  plugins: [react()],
  // In production the backend serves the panel at /manage (the game is at /); in development it is at the root.
  base: command === "build" ? "/manage/" : "/",
  // /assets is the game's images on the backend, so the panel's own bundle goes to /panel
  build: { assetsDir: "panel" },
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": BACKEND,
      "/assets": BACKEND,
    },
  },
}));
