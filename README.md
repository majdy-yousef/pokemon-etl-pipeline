# Pokémon ETL Pipeline

[![CI](https://github.com/majdy-yousef/pokemon-etl-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/majdy-yousef/pokemon-etl-pipeline/actions/workflows/ci.yml)

A Dockerized ETL pipeline that extracts Pokémon data from the public PokeAPI, transforms nested API responses into relational tables, and loads the result into PostgreSQL.

The project demonstrates practical Data Engineering work: REST API extraction, retry handling, pandas transformations, normalized schema design, transactional loading, configuration management, Docker-based execution, and automated tests.

## Architecture Overview

The pipeline follows a modular extract-transform-load design with quality gates before data reaches the database:

![Pokémon ETL Pipeline Architecture](docs/assets/pokemon-etl-architecture.png)

Main flow:

1. Extract Pokémon reference data and entity data from PokeAPI.
2. Flatten nested JSON into pandas DataFrames.
3. Validate required columns before transformation.
4. Map names such as `type_name`, `move_name`, and `ability_name` to relational IDs.
5. Validate mapped foreign keys before loading.
6. Load lookup tables, Pokémon records, and relationship tables into PostgreSQL.
7. Validate loaded row counts and inspect the result through pgAdmin or SQL queries.

## Features

- Modular ETL components: `Extractor`, `Transformer`, `Loader`, `DataQualityValidator`, `PokemonPipeline`, `Config`, and `Logger`
- PostgreSQL schema with normalized lookup and relationship tables
- SQLAlchemy-based loading with transaction handling
- Safe insert behavior using `ON CONFLICT DO NOTHING`
- Retry logic for API requests
- YAML configuration for Pokémon ID ranges and database settings
- Environment-variable overrides for sensitive database credentials
- Docker Compose setup with PostgreSQL, pgAdmin, and the ETL application
- File logging with Berlin timezone timestamps
- Pytest-based unit and integration tests
- Poetry-based dependency management

## Project Structure

```text
pokemon-etl-pipeline/
+-- .github/
|   +-- workflows/
|       +-- ci.yml
+-- config/
|   +-- config.yml
+-- docker/
|   +-- .env.example
|   +-- docker-compose.yml
|   +-- Dockerfile
+-- etl/
|   +-- __init__.py
|   +-- config.py
|   +-- exceptions.py
|   +-- extract.py
|   +-- load.py
|   +-- logging_utils.py
|   +-- pipeline.py
|   +-- quality.py
|   +-- transform.py
+-- logs/
|   +-- log.log
+-- sql/
|   +-- schema.sql
+-- tests/
|   +-- conftest.py
|   +-- integration/
|   |   +-- test_pipeline_integration.py
|   +-- unit/
|       +-- test_config.py
|       +-- test_extract.py
|       +-- test_load.py
|       +-- test_pipeline.py
|       +-- test_quality.py
|       +-- test_transform.py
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
- ruff
- mypy

## Dependency Management

This project uses Poetry as the single source of truth for Python dependencies.

- Runtime dependencies are defined in `pyproject.toml`.
- Locked dependency versions are stored in `poetry.lock`.
- Development tools such as pytest, ruff, and mypy are defined in the Poetry dev dependency group.
- Docker installs dependencies from the same Poetry files used for local development.

Install all dependencies for local development:

```bash
poetry install
```

Install only runtime dependencies:

```bash
poetry install --only main
```

Run tests locally after installing dev dependencies:

```bash
poetry run pytest -q
```

Run Ruff linting:

```bash
poetry run ruff check .
```

Apply Ruff formatting:

```bash
poetry run ruff format .
```

Check formatting without changing files:

```bash
poetry run ruff format . --check
```

## Configuration

The pipeline reads default settings from:

```text
config/config.yml
```

The config file defines:

- database name
- schema name
- database host and port
- Pokémon ID range to extract

Sensitive database values should be provided through environment variables in `docker/.env`. The application supports these overrides:

- `POSTGRES_DB`
- `POSTGRES_SCHEMA`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`

## Docker Setup

Prerequisites:

- Docker Desktop or Docker Engine
- Docker Compose

Create a local environment file:

```bash
cp docker/.env.example docker/.env
```

Edit `docker/.env` if needed:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=change_me
POSTGRES_DB=pokemon_db
POSTGRES_HOST=postgres_db
POSTGRES_PORT=5432
POSTGRES_SCHEMA=pokemon_schema
PGADMIN_DEFAULT_EMAIL=admin@example.com
PGADMIN_DEFAULT_PASSWORD=change_me
```

Start the full environment from the repository root:

```bash
docker compose -f docker/docker-compose.yml up --build
```

This starts:

- PostgreSQL on `localhost:5432`
- pgAdmin on `http://localhost:8081`
- the Pokémon ETL application container

To stop the environment:

```bash
docker compose -f docker/docker-compose.yml down
```

To remove the database volume as well:

```bash
docker compose -f docker/docker-compose.yml down -v
```

## pgAdmin Access

Open pgAdmin:

```text
http://localhost:8081
```

Login with the values from `docker/.env`:

- Email: `PGADMIN_DEFAULT_EMAIL`
- Password: `PGADMIN_DEFAULT_PASSWORD`

Register the PostgreSQL server in pgAdmin:

- Host: `postgres_db`
- Port: `5432`
- Database: `pokemon_db`
- Username: `POSTGRES_USER`
- Password: `POSTGRES_PASSWORD`

## ETL Steps

### Extract

The extractor retrieves data from PokeAPI:

- Pokémon types
- Pokémon moves
- Pokémon abilities
- Pokémon entity data including stats, dimensions, moves, abilities, and types

### Transform

The transformer maps extracted relationship data to lookup table IDs:

- `type_name` -> `type_id`
- `move_name` -> `move_id`
- `ability_name` -> `ability_id`

This produces clean relational tables for PostgreSQL.

### Load

The loader inserts data into PostgreSQL using SQLAlchemy.

The pipeline loads tables in dependency order:

1. `types`
2. `moves`
3. `abilities`
4. `pokemons`
5. `pokemon_types`
6. `pokemon_moves`
7. `pokemon_abilities`

Inserts use:

```sql
INSERT ... ON CONFLICT DO NOTHING;
```

This keeps repeated runs from inserting duplicate primary-key relationships.

## Data Quality Checks

The pipeline validates data at three points:

- after extraction: required columns must exist in reference and Pokémon DataFrames
- after transformation: mapped foreign keys such as `type_id`, `move_id`, and `ability_id` must not be null
- after loading: database row counts must be at least as high as the current batch size

Failed validations raise a controlled `DataQualityError` and stop the pipeline before bad data can continue downstream.

## Idempotent Loading Behavior

The database schema uses primary keys for entity and relationship tables. Lookup tables also enforce unique names:

- `types.type_name`
- `moves.move_name`
- `abilities.ability_name`

The loader uses PostgreSQL `ON CONFLICT DO NOTHING`, so repeated pipeline runs skip rows that already exist instead of inserting duplicates. This is sufficient for the current append/refresh behavior because PokeAPI reference names and Pokémon IDs are treated as stable source keys. If mutable source attributes need to be synchronized later, the loader should be extended with `ON CONFLICT DO UPDATE` for the affected tables.

## Expected Database Tables

After a successful run, PostgreSQL contains these tables in the `pokemon_schema` schema:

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

Example output shape:

```text
pokemon_id | name       | hp | attack | defense | speed
-----------+------------+----+--------+---------+------
1          | bulbasaur  | 45 | 49     | 49      | 45
2          | ivysaur    | 60 | 62     | 63      | 60
3          | venusaur   | 80 | 82     | 83      | 80
```

## Testing

The project contains pytest tests under:

```text
tests/unit/
tests/integration/
```

Run all tests:

```bash
poetry run pytest -q
```

Run only unit tests:

```bash
poetry run pytest tests/unit -q
```

Run only integration tests:

```bash
poetry run pytest tests/integration -q
```

The integration tests mock external API and database boundaries, so they do not require live PokeAPI or PostgreSQL access.

## Logging

Logs are written to:

```text
logs/log.log
```

The logger records pipeline events and errors with timestamps in the `Europe/Berlin` timezone. This gives a traceable execution history for debugging and operational review.

## Data Engineering Skills Demonstrated

This project demonstrates:

- REST API extraction with retry behavior
- JSON-to-tabular transformation using pandas
- normalized relational modeling
- lookup and relationship-table mapping
- transactional database loading
- idempotent insert strategy
- Dockerized local infrastructure
- environment-based secret handling
- structured logging
- automated unit and integration testing
- reproducible dependency management with Poetry

## Portfolio Summary

This is a portfolio-ready Python Data Engineering project using pandas, PostgreSQL, SQLAlchemy, Docker, and a public REST API. It shows how to design and implement a small but realistic ETL pipeline with modular code, configuration management, retry handling, normalized database tables, transaction-based loading, logging, and automated tests.

## Author

Majdy Yousef  
Data Engineer