# Run services locally (host connects via localhost) make up-local
up-local:
    ENV_FILE=.env.local docker-compose --env-file .env.local up --build -d

# Run services in Docker (containers connect via db) make up-docker
up-docker:
    ENV_FILE=.env.docker docker-compose --env-file .env.docker up --build -d

# Stop and remove containers + volumes make down
down:
    docker-compose down -v

# Run Alembic migrations locally (host environment) make migrate-local
migrate-local:
    alembic -x env_file=.env.local upgrade head

# Run Alembic migrations inside Docker (alembic service) make migrate-docker
migrate-docker:
    docker-compose run --rm alembic upgrade head

# Create new Alembic revision (local dev) make migrate-docker
revision-local:
    alembic -x env_file=.env.local revision --autogenerate -m "$(msg)"

# Create new Alembic revision (docker) make migrate-docker
revision-docker:
    docker-compose run --rm alembic revision --autogenerate -m "$(msg)"
