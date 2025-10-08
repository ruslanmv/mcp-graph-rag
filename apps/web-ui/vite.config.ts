import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Use VITE_BFF_URL in production; dev proxy helps when BFF runs on localhost:8020
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      "/chat": { target: "http://localhost:8020", changeOrigin: true },
      "/upload": { target: "http://localhost:8020", changeOrigin: true },
      "/emendamenti": { target: "http://localhost:8020", changeOrigin: true }
    }
  }
});
