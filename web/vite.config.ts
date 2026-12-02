import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run build` writes into the Python package, where `foresight cockpit` serves it.
// `npm run dev` proxies the JSON API to a running `foresight cockpit`.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: { outDir: "../foresight/ui/static", emptyOutDir: true, assetsInlineLimit: 0 },
  server: { port: 5175, proxy: { "/api": "http://127.0.0.1:8767" } },
});
