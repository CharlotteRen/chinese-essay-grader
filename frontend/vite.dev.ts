import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// 固定浏览器来源，让开发模式与日常模式共用 IndexedDB。
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 8765,
    strictPort: true,
    proxy: { "/api": "http://127.0.0.1:8766" },
  },
});
