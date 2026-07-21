import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
from sqlalchemy import create_engine
from testcontainers.postgres import PostgresContainer


@pytest.fixture
def extracted_data():
    ref = {
        "types": pd.DataFrame({"type_id": [7], "type_name": ["water"]}),
        "moves": pd.DataFrame({"move_id": [8], "move_name": ["water-gun"]}),
        "abilities": pd.DataFrame({"ability_id": [9], "ability_name": ["torrent"]}),
    }
    poke = {
        "specs_df": pd.DataFrame(
            {"pokemon_id": [7], "name": ["squirtle"], "height": [5], "weight": [90]}
        ),
        "types_df": pd.DataFrame({"pokemon_id": [7], "type_name": ["water"]}),
        "moves_df": pd.DataFrame({"pokemon_id": [7], "move_name": ["water-gun"]}),
        "abilities_df": pd.DataFrame({"pokemon_id": [7], "ability_name": ["torrent"], "slot": [1]}),
    }

    return ref, poke


@pytest.fixture
def load_all_inputs():
    engine = MagicMock()
    conn = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn

    ref = {
        "types": pd.DataFrame({"type_id": [2], "type_name": ["fire"]}),
        "moves": pd.DataFrame({"move_id": [2], "move_name": ["scratch"]}),
        "abilities": pd.DataFrame({"ability_id": [2], "ability_name": ["blaze"]}),
    }
    poke = {"specs_df": pd.DataFrame({"pokemon_id": [4], "name": ["charmander"]})}
    transformed = {
        "ptypes": pd.DataFrame({"pokemon_id": [4], "type_id": [2]}),
        "pmoves": pd.DataFrame({"pokemon_id": [4], "move_id": [2]}),
        "pabilities": pd.DataFrame({"pokemon_id": [4], "ability_id": [2], "slot": [1]}),
    }

    return transformed, ref, poke, engine


@pytest.fixture
def pokeapi_payloads():
    fixture_dir = Path(__file__).parent / "fixtures" / "pokeapi"
    return {
        "types": json.loads((fixture_dir / "types.json").read_text(encoding="utf-8")),
        "moves": json.loads((fixture_dir / "moves.json").read_text(encoding="utf-8")),
        "abilities": json.loads((fixture_dir / "abilities.json").read_text(encoding="utf-8")),
        "pokemon_1": json.loads((fixture_dir / "pokemon_1.json").read_text(encoding="utf-8")),
    }


@pytest.fixture
def postgres_database(monkeypatch):
    schema_name = "pokemon_schema"

    with PostgresContainer("postgres:16-alpine") as postgres:
        host = postgres.get_container_host_ip()
        port = int(postgres.get_exposed_port(5432))
        database = postgres.dbname
        username = postgres.username
        password = postgres.password

        monkeypatch.setenv("POSTGRES_DB", database)
        monkeypatch.setenv("POSTGRES_SCHEMA", schema_name)
        monkeypatch.setenv("POSTGRES_USER", username)
        monkeypatch.setenv("POSTGRES_PASSWORD", password)
        monkeypatch.setenv("POSTGRES_HOST", host)
        monkeypatch.setenv("POSTGRES_PORT", str(port))

        engine = create_engine(
            postgres.get_connection_url(driver="psycopg2"),
            connect_args={"options": f"-csearch_path={schema_name}"},
        )
        schema_sql = Path("sql/schema.sql").read_text(encoding="utf-8")
        with engine.begin() as conn:
            conn.exec_driver_sql(schema_sql)

        try:
            yield {
                "engine": engine,
                "schema": schema_name,
                "host": host,
                "port": port,
                "database": database,
                "username": username,
                "password": password,
            }
        finally:
            engine.dispose()
