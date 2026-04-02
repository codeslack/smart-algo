# SmartAlgo Project

This project runs a **FastAPI backend** and a **frontend (React/Vue/Next)** using **Docker** for both development and production.  
Routing and HTTPS are handled by **Traefik** with **mkcert** certificates.

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose installed
- mkcert installed and local CA trusted
- Add to your hosts file:
127.0.0.1 smart-algo.test

Code

---

## 🛠 Development Workflow

Development uses **hot-reload** for both backend and frontend.

```bash
docker compose up
Backend → runs uvicorn --reload

Frontend → runs npm run dev

Traefik → routes everything under https://smart-algo.test

Green padlock → mkcert certs mounted in traefik/certs

Dev URLs
Frontend → https://smart-algo.test

Backend API → https://smart-algo.test/api

Traefik Dashboard → http://localhost:8080

📦 Production Workflow
Production uses optimized builds (no hot-reload).

bash
docker compose -f docker-compose.yml up --build -d
Backend → runs uvicorn (no reload)

Frontend → built static assets served by nginx inside container

Traefik → routes / to frontend and /api to backend

Prod URLs
Frontend → https://smart-algo.test

Backend API → https://smart-algo.test/api

📂 Project Structure
Code
SmartAlgo/
├── backend/
│   ├── Dockerfile
│   └── app/main.py
├── frontend/
│   ├── Dockerfile
│   └── src/
├── traefik/
│   ├── traefik.yml
│   └── certs/
│       ├── smart-algo.crt
│       └── smart-algo.key
├── docker-compose.yml
└── docker-compose.override.yml
🔑 Notes
No Dockerfile.dev needed → dev behavior is handled by docker-compose.override.yml.

mkcert certs → place generated certs in traefik/certs as smart-algo.crt and smart-algo.key.

Traefik vs Nginx → Traefik is the default proxy. If you prefer Nginx, you can add nginx.conf and swap the proxy service.

✅ Summary
docker compose up → Development (hot-reload)

docker compose -f docker-compose.yml up --build -d → Production (optimized)

Both served under https://smart-algo.test with mkcert TLS

Code

---