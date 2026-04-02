# SmartAlgo Dev/Prod Workflow Cheat‑Sheet

## 🚀 Developer Mode (Live Reload)
Run with local code mounted, auto‑reload on file changes:
```bash
docker-compose -f docker-compose.yml -f docker-compose.override.yml up


## 📦 Production Mode (Stable Build)
Run reproducible containers from built images:
```bash
docker-compose up --build -d

## 🔍 Logs & Debugging
- SmartAlgo logs:
docker-compose logs smartalgo
- Prometheus logs:
docker-compose logs prometheus
- Grafana logs:
docker-compose logs grafana



🔄 Restart Services
- Restart SmartAlgo only:
docker-compose restart smartalgo
- Restart all services:
docker-compose restart



🛠 Recovery
- Copy code back from container if local files are lost:
docker cp smartalgo:/app ./restored_code
- Tear down everything (including volumes):
docker-compose down -v



📅 Daily Rhythm
- Morning coding → run dev profile, edit freely, see live reload.
- During coding → test endpoints at http://localhost:8000, metrics at http://localhost:9090, dashboards at http://localhost:3000.
- End of day → commit changes to Git, rebuild with prod profile to verify reproducibility.

🔹 Workflow Diagram
 ┌───────────────────────────┐
 │   Local Development       │
 │   (VS Code + pip)         │
 │                           │
 │ - Install packages locally│
 │ - VS Code checks imports  │
 │ - Red underlines vanish   │
 └─────────────┬─────────────┘
               │
               ▼
 ┌───────────────────────────┐
 │   Docker Compose          │
 │   (Dev vs Prod Profiles)  │
 │                           │
 │ - Dev: live reload mount  │
 │ - Prod: stable build      │
 │ - Prometheus + Grafana    │
 └─────────────┬─────────────┘
               │
               ▼
 ┌───────────────────────────┐
 │   Production Deployment   │
 │   (Server / Cloud)        │
 │                           │
 │ - Run same Docker images  │
 │ - Monitoring via Grafana  │
 │ - Scalable, reliable      │
 └───────────────────────────┘
