import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import flowbiteReact from "flowbite-react/plugin/vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(), 
    tailwindcss(), 
    flowbiteReact()
  ],
  server: {
    host: true, // Allows Vite to be reached from outside the container
    port: 5173,
    strictPort: true,
    allowedHosts: true, // BEST FIX: Automatically allows 'frontend', 'localhost', etc.
    watch: {
      usePolling: true, // REQUIRED: Ensures Windows file changes sync to Docker
      interval: 100,
    },
  },
});
