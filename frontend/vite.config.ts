import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    strictPort: true,
    cors: false,
    proxy: {
      "/api": {
        target: loadEnv(mode, ".", "TRIPSATHI_").TRIPSATHI_API || "http://127.0.0.1:8000",
        changeOrigin: false,
      },
    },
  },
}));
