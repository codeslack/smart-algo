import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    watch: {
      usePolling: true, # Fixes Windows file detection
    },
    hmr: {
      clientPort: 8443, # Tells the browser to talk to the Proxy port for updates
    },
    host: true,
    port: 5173,
  },
})



export default defineConfig({
  server: {
    watch: {
      usePolling: true, // Required for Docker on Windows to detect changes
    },
    host: true, // Listen on all network interfaces
    hmr: {
      path: 'ws',   # Web socket path for hot reload
    }
  }
})
