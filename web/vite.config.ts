import { defineConfig } from "vite";

// In development the Python server runs on :8000 and Vite proxies to it.
export default defineConfig({
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/ws": { target: "ws://127.0.0.1:8000", ws: true },
    },
  },
});
