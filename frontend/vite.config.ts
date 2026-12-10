import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { version } from "./package.json";

// In development the game talks to the backend (port 8001) through Vite's proxy: /api/v1/* is the game's API and
// /assets/* its images. In production the backend serves the build (frontend/dist) from the same address.
const BACKEND = process.env.RCS_BACKEND || "http://127.0.0.1:8001";

export default defineConfig({
  plugins: [react()],
  // the game's version, kept in package.json (history in docs/versoes.md)
  define: { __APP_VERSION__: JSON.stringify(version) },
  // /assets is the game's images on the backend, so the game's own bundle goes to /game
  build: {
    assetsDir: "game",
    target: "es2020",
    rollupOptions: {
      output: {
        manualChunks: { react: ["react", "react-dom", "react-router-dom"] },
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5174,
    strictPort: true,
    proxy: { "/api": BACKEND, "/assets": BACKEND },
  },
});
