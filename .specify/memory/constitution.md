# Quality-Graph Project Constitution

<!--
Sync Impact Report:
- Version: 1.0.0
- Modified principles: N/A (initial version)
- Added sections: All
- Removed sections: N/A
- Templates requiring updates: N/A (initial setup)
-->

## Core Principles

### I. Layered Architecture Strict Separation

**Principle**: Request flow MUST follow API → Service → Repository layers. Cross-layer calls are prohibited.

- API layer (`api/`) handles request/response processing and parameter validation only
- Service layer (`services/`) contains all business logic, accessed via Repository for data
- Repository layer (`models/repositories/`) handles all database CRUD operations
- API layer MUST NOT directly access database or Repository
- Service layer MUST NOT directly construct HTTP responses
- All API input MUST be validated through Pydantic schemas

**Rationale**: Strict separation ensures testability, maintainability, and clear responsibility boundaries.

### II. Async-First

**Principle**: All I/O operations MUST be implemented asynchronously.

- Database operations use SQLAlchemy async + asyncpg
- HTTP client calls use httpx async with async/await pattern
- FastAPI endpoints MUST be defined with async def
- Blocking operations MUST be wrapped with ThreadPoolExecutor
- Synchronous implementation requires explicit justification (documented)

**Rationale**: Maximize FastAPI performance for high throughput and low latency in I/O-intensive data collection scenarios.

### III. Test-Driven Development (TDD - Mandatory)

**Principle**: All new features MUST be developed test-first.

- **Red-Green-Refactor cycle**: Write test → Confirm failure → Implement → Confirm pass → Refactor
- Test coverage target: minimum 80% (critical business logic 90%+)
- Test file pattern: `test_*.py`
- Test execution order: `test_clean_data.py` → `test_setup_data.py` → functional tests
- pytest-asyncio for async test support
- Mocks should be minimal (prefer actual integration tests)

**Rationale**: Ensure code quality, safe refactoring, and serve as living documentation.

### IV. Event-Driven Architecture

**Principle**: Asynchronous task processing MUST use event-driven patterns.

- **Celery** for distributed async task processing (push retries, batch operations)
- **APScheduler** for in-process scheduled tasks (data collection scheduling)
- **Redis** as Celery Broker and state cache
- All async tasks MUST be idempotent (handle duplicate delivery)
- Push deduplication via Redis keys (`push:dedup:{project_id}:{stage}:{type}`)
- Webhook idempotency via Redis keys (`webhook:idempotent:{event_id}`)

**Rationale**: Decouple data collection, stage detection, and push notification for reliability and scalability.

### V. Resilience and Error Handling

**Principle**: All external dependencies MUST implement resilience patterns.

- **Circuit Breaker Pattern**:
  - Failure threshold: 3 consecutive failures → open
  - Timeout: 60 seconds before half-open transition
  - Applied to: HTTP calls to external systems (GitLab, SonarQube, etc.)
- **Retry Pattern**:
  - Exponential backoff (1s → 2s → 4s)
  - Maximum retry count: 3
  - Only retryable errors (4xx errors are NOT retried)
- **Timeout Pattern**:
  - All external calls MUST have timeout configured
  - Default: HTTP 30s, Database 10s
- Error code system: XXYYZZ format
  - XX: Module identifier (10=project, 20=collector, 30=pusher, 40=stage, 50=rule)
  - YY: Feature/module identifier
  - ZZ: Specific error number

**Rationale**: Build tolerance for transient failures and improve overall system availability.

### VI. Observability

**Principle**: The application MUST implement comprehensive observability.

- **Structured Logging**:
  - Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
  - Required fields: timestamp, service_name, correlation_id, project_id
  - JSON format log output (production)
  - Sensitive information masking MANDATORY (tokens, phone numbers)
- **Request Logging Middleware**:
  - Log all incoming requests with method, path, status_code, duration
  - Attach correlation_id to every request
- **Health Check**:
  - `GET /health` endpoint checking DB + Redis connectivity

**Rationale**: Enable rapid problem detection, diagnosis, and operational visibility.

### VII. Security First

**Principle**: Security MUST be built in from the design phase.

- **Authentication & Authorization**:
  - JWT Token based authentication
  - RBAC role-based access control (admin / member)
  - Principle of least privilege
- **Data Protection**:
  - Credentials managed via environment variables (.env file, never committed)
  - API keys and passwords hashed before storage
  - Database connection strings in environment variables
- **Input Validation**:
  - All API input validated through Pydantic schemas
  - SQL injection prevention (SQLAlchemy parameterized queries)
  - Webhook signature verification (GitLab Secret Token, SonarQube HMAC)
- **Dependency Management**:
  - Regular security scanning (pipenv check)
  - No packages with known vulnerabilities

**Rationale**: Prevent data leaks and security breaches, protect business and user data.

## Architecture Patterns

### State Machine Pattern

**Applied to**: Project stage lifecycle management (6 engineering phases)

- States: proposal → design → dev_test → release → monitoring → closing
- `stage_state_manager.py` manages state transitions
- Each state inherits from `abstract_state.py`
- Invalid state transitions MUST raise explicit errors
- Stage change events recorded in `stage_change_log`

### Strategy + Plugin Architecture

**Applied to**: Data collectors and push notification strategies

- Plugins configured via `plugins.json`
- Clear interface definitions (abstract base classes)
- Dynamic plugin loading (runtime configurable)
- Plugin independence guaranteed
- Collectors: `abstract_collector.py` → GitLab, SonarQube, TesTa, etc.
- Pushers: `abstract_pusher.py` → DingTalk, etc.

### Repository Pattern

**Applied to**: All data access operations

- Inherit from `AbstractRepository`
- Separate data access logic from business logic
- Enable easy mocking for tests
- Consistent async CRUD operation interface
- All operations MUST be async

## Technical Constraints

### Required Tech Stack

- **Language**: Python 3.12+
- **Web Framework**: FastAPI
- **Database**: PostgreSQL + SQLAlchemy async + asyncpg
- **Database Migration**: Alembic
- **Cache/Messaging**: Redis
- **Scheduled Tasks**: APScheduler (in-process) + Celery Beat (distributed)
- **HTTP Client**: httpx async
- **Template Engine**: Jinja2
- **Container**: Docker & Docker Compose
- **Dependency Management**: Pipenv

### Code Quality Standards

- **Linting & Formatting**: ruff (configured in pyproject.toml)
- **Type Checking**: mypy
- **Type Hints**: All function parameters and return values MUST have type hints
- **PEP 8**: Python coding convention compliance
- **Comments**: English (explain "why", let code express "what")
- **Execution**: `pipenv run lint`, `pipenv run format`, `pipenv run typecheck`

### Documentation Requirements

- **Code comments & log messages**: English
- **Primary documentation**: English (README.md, CLAUDE.md)
- **Supplementary documentation**: Chinese allowed
- **Variable & function names**: English only
- **Error messages**: English (with error codes for lookup)

## Development Workflow

### Branch Strategy

- **Main branch**: main
- **Feature development**: feature/* branches
- **Bug fixes**: bugfix/* branches
- **Hotfixes**: hotfix/* branches
- Direct commits to main prohibited (pull request required)

### Commit Convention

- **Conventional Commits** format:
  - `feat:` new feature
  - `fix:` bug fix
  - `docs:` documentation changes
  - `test:` test additions/modifications
  - `refactor:` refactoring
  - `chore:` other changes
- Commit messages in English
- 1 commit = 1 logical change

### Code Review

- All changes require code review
- Verify constitution compliance
- Check test coverage
- Security-focused review
- Provide constructive feedback

## Performance Standards

### Response Time Targets

- **API Response**: 95th percentile under 500ms
- **Database Query**: Average under 100ms
- **Push Notification**: End-to-end under 5 seconds

### Scalability Requirements

- **Concurrent connections**: Support minimum 500 concurrent users
- **Horizontal scaling**: Stateless application design
- **Database**: Connection pooling with async session management

## Governance

### Constitution Authority

This constitution takes precedence over all development practices. When in doubt about technical decisions or design choices, follow the principles in this constitution.

### Constitution Amendment

- Constitution changes require explicit approval process
- Versioning (Semantic Versioning):
  - **MAJOR**: Backward-incompatible governance changes, principle removal/redefinition
  - **MINOR**: New principle/section additions, significant guidance expansion
  - **PATCH**: Clarifications, wording fixes, typo corrections, non-semantic improvements
- Change history documented as Sync Impact Report

### Compliance Verification

- All pull requests verified for constitution compliance
- Automatable rules integrated into CI/CD pipeline
- Complexity increases require clear justification and approval
- Regular compliance reviews (quarterly)

### Exception Handling

- If a principle cannot be followed, document explicitly (ADR: Architecture Decision Records)
- Record reason, impact scope, and alternatives for exceptions
- Temporary exceptions MUST have an expiration date

### Runtime Guidance

For detailed implementation guidance, refer to each service's development documentation and CLAUDE.md.

---

**Version**: 1.0.0 | **Ratified**: 2025-02-26 | **Last Amended**: 2025-02-26
