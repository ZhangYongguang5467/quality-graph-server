# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## Project Overview

Quality Graph is a single-application Python backend for software quality management. It collects quality metrics from external tools (GitLab, SonarQube, etc.), evaluates them against configurable rules, and pushes notifications (DingTalk, etc.). Projects progress through 6 lifecycle stages with enforced state transitions.

## Architecture

### Layered Architecture

```
Request → API Routes (api/v1/) → Services (services/) → Repositories (models/repositories/) → PostgreSQL
                                      ↓
                                 logics/      (pure functions, stateless computation)
                                 states/      (stage state machine, State Pattern)
                                 strategies/  (collectors/pushers, Strategy + Plugin Pattern)
```

### Key Technologies
- **Python 3.12+** with FastAPI for async REST APIs
- **PostgreSQL** + SQLAlchemy async + asyncpg for persistence
- **Alembic** for database migrations
- **Redis** for caching, Celery broker, and push deduplication
- **Celery** + APScheduler for async tasks and scheduled collection
- **httpx** async for external API calls (with circuit breaker, retry, timeout)
- **Jinja2** for notification message templates
- **Docker & Docker Compose** for containerization
- **Pipenv** for dependency management
- **ruff** for linting/formatting, **mypy** for type checking

### Design Patterns
1. **State Machine** (Stage Service): proposal → design → dev_test → release → monitoring → closing
2. **Strategy + Plugin** (Collectors/Pushers): dynamic loading via plugins.json
3. **Repository Pattern**: async CRUD via AbstractRepository base class

### Error Code Structure
XXYYZZ format:
- XX: Module (10=project, 20=collection, 30=push, 40=stage, 50=rule)
- YY: Feature identifier
- ZZ: Specific error number

## Common Development Commands

### Quick Start

```bash
# Install dependencies
pipenv install --dev

# Copy environment file
cp .env.example .env
# Edit .env with your database credentials

# Start infrastructure (PostgreSQL + Redis)
docker compose up -d postgres redis

# Run database migrations
pipenv run alembic upgrade head

# Start the application
pipenv run python run.py
```

### Docker Compose (Full Stack)

```bash
# Start all services (app + celery-worker + celery-beat + postgres + redis)
docker compose up -d

# View logs
docker compose logs -f app
docker compose logs -f celery-worker

# Stop all services
docker compose down
```

### Testing

```bash
# Run all tests
pipenv run test

# Run specific test file
pipenv run pytest tests/test_api/test_health.py -v

# Run with coverage
pipenv run pytest --cov=app tests/
```

### Code Quality

```bash
# Lint check
pipenv run lint

# Auto-fix lint issues
pipenv run ruff check --fix app/

# Format code
pipenv run format

# Type check
pipenv run typecheck
```

### Database Migrations

```bash
# Create a new migration
pipenv run alembic revision --autogenerate -m "description"

# Apply migrations
pipenv run alembic upgrade head

# Rollback one step
pipenv run alembic downgrade -1
```

## Project Structure

```
app/
├── api/v1/          # API route handlers
├── config/          # Settings (reads .env)
├── database/        # SQLAlchemy async engine/session setup
├── models/          # ORM models + repositories/
├── schemas/         # Pydantic request/response models
├── services/        # Business logic (states/, strategies/, logics/)
├── cron/            # APScheduler scheduled tasks
├── tasks/           # Celery async tasks
├── enums/           # Enum definitions
├── exceptions/      # Error codes + exception classes
├── dependencies/    # FastAPI dependency injection
├── middleware/      # Request logging middleware
├── utils/           # HTTP client, config helpers
└── templates/       # Jinja2 notification templates
migrations/          # Alembic migration versions
tests/               # pytest test suite
```

## Conventions

### Code Style
- All code, comments, and log messages in English
- Type hints required on all functions
- Async/await for all I/O operations
- PEP 8 via ruff enforcement
- No commented-out code in production

### Testing
- Test execution order: test_clean_data → test_setup_data → feature tests
- Async tests use pytest-asyncio (strict mode)
- Fixtures in conftest.py
- Target coverage: 80%

### Git
- Commit messages in English
- Branch naming: feature/*, bugfix/*, hotfix/*

### Security
- Never commit secrets or API keys
- Use .env for credentials
- Pydantic validation on all API inputs
- Webhook signature verification
