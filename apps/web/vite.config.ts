import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
  build: {
    target: "es2022",
    sourcemap: true,
    rollupOptions: {
      output: {
        // MapLibre pesa piu di tutto il resto dell'applicazione: tenerlo in un
        // chunk separato permette di misurare il bundle e di servire la vista
        // tabellare senza scaricare il motore di mappa.
        manualChunks: { maplibre: ["maplibre-gl", "pmtiles"] },
      },
    },
  },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
