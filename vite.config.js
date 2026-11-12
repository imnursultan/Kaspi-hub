import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Бэкенд (server.py) слушает 8000. В dev всё, что начинается с /api,
// уходит туда, чтобы фронтенд не упирался в CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
    },
  },
});
