# Pokémon ETL Pipeline
A modular ETL pipeline that extracts Pokémon data from the public PokeAPI, transforms it into relational tables, and loads everything into a PostgreSQL database.  
The project runs fully inside Docker and uses structured logging, YAML configuration, and clean ETL architecture.

## Features
- Modular ETL components: Extractor, Transformer, Loader, Pipeline, Config, Logger  
- Centralized error handling (`ExtractError`, `TransformError`, `LoadError`, `ConfigError`)  
- Custom logging (file + console, Berlin timezone)  
- Fully Dockerized setup with PostgreSQL and pgAdmin  
- YAML-based configuration (Pokémon ID range, DB credentials, schema)  
- Clean, production-style project structure  

## Project Structure
    project/
    ├── config/
    │   └── config.yml
    │
    ├── docker/
    │   ├── .env
    │   ├── docker-compose.yml
    │   └── Dockerfile
    │
    ├── etl/
    │   ├── __init__.py
    │   ├── config.py
    │   ├── exceptions.py
    │   ├── extract.py
    │   ├── load.py
    │   ├── logging_utils.py
    │   ├── pipeline.py
    │   └── transform.py
    │
    ├── logs/
    │   └── log.log
    │
    ├── sql/
    │   └── schema.sql
    │
    ├── pyproject.toml
    ├── README.md
    └── requirements.txt

## ETL Steps
### **Extract**
Retrieves raw data from the PokeAPI, including:
- Pokémon types
- Pokémon moves
- Pokémon abilities
- Complete Pokémon entity data: specifications, stats, move set, abilities, and types

### **Transform**
Maps and enriches Pokémon data by joining it with reference tables:
- types → type_id
- moves → move_id
- abilities → ability_id

## **Load**
Loads all processed tables into PostgreSQL using SQLAlchemy with safe inserts:

```sql
INSERT ... ON CONFLICT DO NOTHING;
```

## Configuration
The pipeline is configured through the `config/config.yml` file.
It defines:
- database settings
- schema
- Pokémon ID range 

## Run the Pipeline
Start the entire ETL environment using Docker:

```bash
docker compose up
```

#### This launches:
- the ETL pipeline
- PostgreSQL
- pgAdmin (available at http://localhost:8081)

#### pgAdmin Credentials
Login to pgAdmin using the credentials defined in docker-compose.yml:
- Email: admin@pokemon.com
- Password: admin123

## Logging
The project uses a custom logging system with separate outputs:

- **File logs:** `logs/log.log`  
  - Contains all log levels (DEBUG → ERROR)  
  - Used for full pipeline traceability  

- **Console logs:**  
  - Only ERROR-level messages  
  - Keeps Docker output clean  

All timestamps are automatically converted to the *Europe/Berlin* timezone.

# Author
**Majdy Yousef**  
Data Engineer 
