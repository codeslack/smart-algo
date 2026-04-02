# Build image
docker build -t smartalgo .

# Run container
docker run -p 8000:8000 smartalgo

# Or with Compose:
docker-compose up --build



# or  Kubernetes manifests #

# Build & Push Image
docker build -t <registry>/smartalgo:latest .
docker build -t yourusername/smartalgo:latest .
docker build -t mailinfo/smartalgo:latest .

docker push <registry>/smartalgo:latest
docker push yourusername/smartalgo:latest
docker push mailinfo/smartalgo:latest

# Apply Manifests
kubectl apply -f smartalgo-deployment.yaml
kubectl apply -f prometheus.yaml
kubectl apply -f grafana.yaml





# ----------------------
# docker-compose -f docker-compose.yml -f docker-compose.override.yml up
# docker-compose -f docker-compose.yml -f docker-compose.override.yml up
# docker-compose up --build -d
# ----------------------



🔹 How to Manage Them
List containers

bash
# docker ps -a
Shows all running and stopped containers.

Stop containers

bash
# docker stop <container_id>
Remove containers

bash
# docker rm <container_id>
Or clean up everything:

bash
# docker-compose down
(removes containers but keeps volumes/data unless you add -v).

Prune unused containers

bash
# docker system prune
Cleans up stopped containers, networks, and dangling images.



🔹 How to clean up
Stop everything

bash
docker stop $(docker ps -aq)
Remove stopped containers

bash
docker rm $(docker ps -aq)
Prune unused resources

bash
docker system prune -a
(⚠️ removes all stopped containers, unused images, and networks — safe for dev, but don’t run on production servers casually).





🔹 Best practice for SmartAlgo
Use docker-compose up -d → starts your defined stack (db, app, alembic, plus Prometheus/Grafana if you add them).

Use docker-compose down → stops and removes those containers cleanly.

This way, you won’t accumulate random exited containers.




*** Build and start: ***
# docker-compose up --build -d

*** Check containers: ***
# docker ps

