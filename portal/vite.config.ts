import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Portal builds to dist/, which the FastAPI app serves.
// emptyOutDir is false because the sandbox mount disallows unlink; vite emits
// fresh hashed assets and overwrites index.html, which is enough.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/tools": "http://localhost:8000",
    },
  },
  build: { outDir: "dist", emptyOutDir: false },
});
