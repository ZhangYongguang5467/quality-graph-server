# Quality Graph Server

Software quality metrics collection, evaluation, and notification backend.

## Tech Stack

- Python 3.12+ / FastAPI / SQLAlchemy async + asyncpg / PostgreSQL
- Redis / Celery + APScheduler / httpx async / Jinja2
- Docker Compose (app + celery-worker + celery-beat + postgres + redis)

## Quick Start

```bash
# Install dependencies
pipenv install --dev

# Setup environment
cp .env.example .env

# Start infrastructure
docker compose up -d postgres redis

# Run migrations
pipenv run alembic upgrade head

# Start app
pipenv run python run.py
```

## Docker Compose

```bash
docker compose up -d        # Start all services
docker compose logs -f app   # View app logs
docker compose down          # Stop all
```

## Development

```bash
pipenv run lint       # ruff check
pipenv run format     # ruff format
pipenv run typecheck  # mypy
pipenv run test       # pytest
```

## Project Structure

```
app/           Application code (layered architecture)
migrations/    Alembic database migrations
tests/         Test suite
specs/         Feature specifications (speckit output)
```
