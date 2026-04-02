Rebuild your image so the dependency is installed:

```bash
docker-compose down -v
docker-compose up --build -d
```
Verify logs:
```bash
docker-compose logs -f smartalgo

docker-compose logs -f db

docker logs smartalgo_db          

docker-compose logs -f alembic
```
to restart them:
```bash
docker-compose restart
```
verify
```base
docker-compose ps
(.venv) λ docker-compose ps -a
```

Confirm DB tables
```bash
docker exec -it smartalgo_db psql -U laravue -d db_smartalgo_0001 -c "\dt"



docker-compose config | grep POSTGRES


D:\16102026\SmartAlgo
λ docker exec smartalgo_db pg_isready -U laravue -d db_smartalgo_0001
/var/run/postgresql:5432 - accepting connections

D:\16102026\SmartAlgo
λ docker exec smartalgo_redis redis-cli ping
PONG

D:\16102026\SmartAlgo
λ docker logs smartalgo_backend --tail 50