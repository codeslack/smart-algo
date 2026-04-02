# filepath: Makefile

# Default target
.DEFAULT_GOAL := help

# Colors
GREEN := \033[0;32m
NC := \033[0m


# Path to the venv python (Windows uses \Scripts\python.exe)
VENV_PYTHON = backend/.venv/Scripts/python.exe
VENV_PIP = backend/.venv/Scripts/pip.exe
SCRIPT = backend/scripts/list_routes.py

help:
	@echo "$(GREEN)Available commands:$(NC)"
	@echo "  make dev     - Run development stack with hot-reload"
	@echo "  make prod    - Run production stack"
	@echo "  make build   - Build all images (no cache)"
	@echo "  make clean   - Stop and remove containers, networks, volumes"
	@echo "  make list-routes   - List of routes for API"
	@echo "  make logs    - Tail logs from all services"

healthy:
	docker ps

dev:
	docker compose up

prod:
	docker compose -f docker-compose.yml up --build -d

build:
	docker compose build --no-cache

clean:
	docker compose down -v --remove-orphans

install:
	$(VENV_PIP) install python-multipart

list-routes:
	@set APP_SECRET_KEY=temporary_key && \
	set JWT_SECRET=temporary_jwt && \
	set FERNET_KEYS=key1,key2 && \
	set VALID_BROKERS=broker1 && \
	set REDIS_URL=redis://localhost:6379 && \
	set CORS_ALLOWED_ORIGINS=http://localhost:3000 && \
	$(VENV_PYTHON) $(SCRIPT)

logs:
	docker compose logs -f

