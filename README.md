# Pokémon ETL Pipeline

[![CI](https://github.com/majdy-yousef/pokemon-etl-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/majdy-yousef/pokemon-etl-pipeline/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/downloads/release/python-3130/)
[![Coverage](https://img.shields.io/badge/Coverage-93%25-brightgreen)](#testing)
[![Release](https://img.shields.io/badge/Release-v1.0.0-blue)](#changelog)

A Dockerized Python ETL pipeline that extracts Pokémon data from the public PokeAPI, transforms nested JSON into relational tables, validates data quality, and loads the result into PostgreSQL.

![Pokémon ETL Pipeline Architecture](docs/assets/pokemon-etl-architecture.png)

## What this project demonstrates

- REST API extraction with retry handling
- pandas-based JSON-to-table transformation
- normalized PostgreSQL schema design
- transactional SQLAlchemy loading with idempotent inserts
- data quality checks after extraction, transformation, and loading
- Docker Compose setup with PostgreSQL, pgAdmin, and the ETL application
- automated CI with Ruff, mypy, pytest, coverage reporting, dependency scanning, PostgreSQL integration tests, Docker build, and Docker image scanning

## Architecture

Main flow:

1. Read configuration from `config/config.yml` and environment variables.
2. Extract reference data and Pokémon entity data from PokeAPI.
3. Validate required extracted columns.
4. Transform nested API responses into pandas DataFrames.
5. Map `type_name`, `move_name`, and `ability_name` to relational IDs.
6. Validate mapped foreign keys.
7. Load lookup, entity, and relationship tables into PostgreSQL.
8. Validate loaded row counts.

The database tables are loaded in dependency order:

1. `types`
2. `moves`
3. `abilities`
4. `pokemons`
5. `pokemon_types`
6. `pokemon_moves`
7. `pokemon_abilities`

## Project Structure

```text
pokemon-etl-pipeline/
+-- .github/workflows/ci.yml
+-- config/config.yml
+-- docker/
|   +-- .env.example
|   +-- docker-compose.yml
|   +-- Dockerfile
+-- docs/assets/pokemon-etl-architecture.png
+-- etl/
|   +-- config.py
|   +-- exceptions.py
|   +-- extract.py
|   +-- load.py
|   +-- logging_utils.py
|   +-- pipeline.py
|   +-- quality.py
|   +-- transform.py
+-- sql/schema.sql
+-- tests/
|   +-- conftest.py
|   +-- fixtures/pokeapi/
|   +-- integration/
|   +-- unit/
+-- pyproject.toml
+-- poetry.lock
+-- README.md
```

## Technologies

- Python 3.13 in CI
- pandas
- requests
- SQLAlchemy
- PostgreSQL
- pgAdmin
- Docker and Docker Compose
- Poetry
- pytest
- pytest-cov
- Testcontainers for Python
- Ruff
- mypy

## Local Development

Prerequisites:

- Poetry
- Docker daemon for PostgreSQL integration tests

Install dependencies:

```bash
poetry install
```

Run checks locally:

```bash
poetry run ruff check .
poetry run ruff format . --check
poetry run mypy etl
poetry run pytest tests/unit -q
poetry run pytest tests/integration -q
poetry run pytest --cov=etl --cov-report=term-missing
poetry run pip-audit
```

Format code:

```bash
poetry run ruff format .
```

## Configuration

Default configuration is stored in:

```text
config/config.yml
```

Sensitive database values should be provided through `docker/.env`. Supported environment variables:

- `POSTGRES_DB`
- `POSTGRES_SCHEMA`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

## Docker Usage

Create a local environment file:

```bash
cp docker/.env.example docker/.env
```

Start the full stack:

```bash
docker compose -f docker/docker-compose.yml up --build
```

This starts:

- PostgreSQL on `localhost:5432`
- pgAdmin on `http://localhost:8081`
- the Pokémon ETL application container

Stop the stack:

```bash
docker compose -f docker/docker-compose.yml down
```

Remove the database volume as well:

```bash
docker compose -f docker/docker-compose.yml down -v
```

## pgAdmin Access

Open:

```text
http://localhost:8081
```

Use the credentials from `docker/.env`:

- Email: `PGADMIN_DEFAULT_EMAIL`
- Password: `PGADMIN_DEFAULT_PASSWORD`

Register the PostgreSQL server with:

- Host: `postgres_db`
- Port: `5432`
- Database: `pokemon_db`
- Username: `POSTGRES_USER`
- Password: `POSTGRES_PASSWORD`

## Data Quality

`DataQualityValidator` stops the pipeline when required data is missing or inconsistent:

- extracted reference and Pokémon DataFrames must contain required columns
- transformed relation tables must not contain null foreign keys
- loaded row counts must be at least as high as the current batch size

Failed checks raise `DataQualityError`.

## Database Tables

| Table | Purpose |
| --- | --- |
| `pokemons` | Main Pokémon records and base stats |
| `types` | Lookup table for Pokémon types |
| `moves` | Lookup table for Pokémon moves |
| `abilities` | Lookup table for Pokémon abilities |
| `pokemon_types` | Many-to-many relation between Pokémon and types |
| `pokemon_moves` | Many-to-many relation between Pokémon and moves |
| `pokemon_abilities` | Many-to-many relation between Pokémon and abilities |

Example query:

```sql
SELECT
    pokemon_id,
    name,
    hp,
    attack,
    defense,
    speed
FROM pokemon_schema.pokemons
ORDER BY pokemon_id
LIMIT 10;
```

## Testing

Run only unit tests:

```bash
poetry run pytest tests/unit -q
```

Run PostgreSQL integration tests:

```bash
poetry run pytest tests/integration -q
```

Run all tests with coverage:

```bash
poetry run pytest --cov=etl --cov-report=term-missing
poetry run pip-audit
```

Current local coverage is 93%.

The integration tests simulate only the PokeAPI HTTP boundary by returning deterministic JSON fixtures. PostgreSQL is real: tests start a temporary `postgres:16-alpine` container with Testcontainers, execute the project's `sql/schema.sql`, and verify real SQLAlchemy loading, constraints, foreign keys, transactions, rollback behavior, and idempotent `ON CONFLICT DO NOTHING` inserts. No PostgreSQL, SQLAlchemy, loader, transaction, or SQL query behavior is mocked in these integration tests.

Covered integration scenarios:

- successful Extract -> Transform -> Load run into real PostgreSQL
- idempotent repeated pipeline runs without duplicate rows
- data-quality abort before invalid data is loaded
- transaction rollback on a real database constraint failure


## Security Checks

CI runs two security checks:

- `pip-audit` scans Python dependencies installed from Poetry.
- Trivy scans the locally built Docker image for high and critical vulnerabilities.

Run the dependency scan locally:

```bash
poetry run pip-audit
```
## Logging

Logs are written to:

```text
logs/log.log
```

The logger creates the log directory automatically if it does not exist. Timestamps use the `Europe/Berlin` timezone.

## Changelog

### v1.0.0

Initial portfolio-ready release of the Pokémon ETL Pipeline.

- Added modular Extract, Transform, Load, Config, Logger, and DataQualityValidator components.
- Added PostgreSQL schema, SQLAlchemy loading, idempotent inserts, and transaction rollback coverage.
- Added Docker Compose setup with PostgreSQL, pgAdmin, and application container.
- Added unit tests, real PostgreSQL integration tests with Testcontainers, coverage reporting, and CI security scans.
## Author

Majdy Yousef  
Data Engineer