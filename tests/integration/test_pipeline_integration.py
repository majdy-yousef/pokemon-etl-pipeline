from copy import deepcopy
from unittest.mock import MagicMock

import pandas as pd
import pytest
from sqlalchemy import text

from etl.exceptions import DataQualityError, LoadError
from etl.load import Loader
from etl.pipeline import PokemonPipeline
from etl.quality import DataQualityValidator

pytestmark = pytest.mark.integration


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return deepcopy(self.payload)


def _mock_pokeapi(monkeypatch, payloads, pokemon_payload=None, types_payload=None):
    selected_pokemon = pokemon_payload or payloads["pokemon_1"]
    selected_types = types_payload or payloads["types"]

    def fake_get(url, timeout):
        assert timeout == 10
        if "/type/" in url:
            return FakeResponse(selected_types)
        if "/move/" in url:
            return FakeResponse(payloads["moves"])
        if "/ability/" in url:
            return FakeResponse(payloads["abilities"])
        if "/pokemon/1" in url:
            return FakeResponse(selected_pokemon)
        raise AssertionError(f"Unexpected PokeAPI URL in test: {url}")

    monkeypatch.setattr("etl.extract.requests.get", fake_get)


def _pipeline_for_single_pokemon():
    pipeline = PokemonPipeline()
    pipeline.config["pokemon_ids"] = {"start_pokemon_id": 1, "end_pokemon_id": 1}
    return pipeline


def _count_rows(engine, table_name):
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM pokemon_schema.{table_name}")).scalar_one()


def _row_counts(engine):
    return {
        table_name: _count_rows(engine, table_name)
        for table_name in (
            "types",
            "moves",
            "abilities",
            "pokemons",
            "pokemon_types",
            "pokemon_moves",
            "pokemon_abilities",
        )
    }


def _query_all(engine, statement):
    with engine.connect() as conn:
        return conn.execute(text(statement)).mappings().all()


def _assert_expected_loaded_data(engine):
    assert _row_counts(engine) == {
        "types": 2,
        "moves": 2,
        "abilities": 1,
        "pokemons": 1,
        "pokemon_types": 2,
        "pokemon_moves": 2,
        "pokemon_abilities": 1,
    }

    pokemon = _query_all(
        engine,
        """
        SELECT pokemon_id, name, base_experience, height, weight, hp, attack, defense,
               special_attack, special_defense, speed
        FROM pokemon_schema.pokemons
        """,
    )
    assert [dict(row) for row in pokemon] == [
        {
            "pokemon_id": 1,
            "name": "bulbasaur",
            "base_experience": 64,
            "height": 7,
            "weight": 69,
            "hp": 45,
            "attack": 49,
            "defense": 49,
            "special_attack": 65,
            "special_defense": 65,
            "speed": 45,
        }
    ]

    type_relations = _query_all(
        engine,
        """
        SELECT p.name, t.type_name
        FROM pokemon_schema.pokemon_types pt
        JOIN pokemon_schema.pokemons p ON p.pokemon_id = pt.pokemon_id
        JOIN pokemon_schema.types t ON t.type_id = pt.type_id
        ORDER BY t.type_name
        """,
    )
    assert [dict(row) for row in type_relations] == [
        {"name": "bulbasaur", "type_name": "grass"},
        {"name": "bulbasaur", "type_name": "poison"},
    ]

    move_relations = _query_all(
        engine,
        """
        SELECT p.name, m.move_name
        FROM pokemon_schema.pokemon_moves pm
        JOIN pokemon_schema.pokemons p ON p.pokemon_id = pm.pokemon_id
        JOIN pokemon_schema.moves m ON m.move_id = pm.move_id
        ORDER BY m.move_name
        """,
    )
    assert [dict(row) for row in move_relations] == [
        {"name": "bulbasaur", "move_name": "tackle"},
        {"name": "bulbasaur", "move_name": "vine-whip"},
    ]

    ability_relations = _query_all(
        engine,
        """
        SELECT p.name, a.ability_name, pa.slot
        FROM pokemon_schema.pokemon_abilities pa
        JOIN pokemon_schema.pokemons p ON p.pokemon_id = pa.pokemon_id
        JOIN pokemon_schema.abilities a ON a.ability_id = pa.ability_id
        """,
    )
    assert [dict(row) for row in ability_relations] == [
        {"name": "bulbasaur", "ability_name": "overgrow", "slot": 1}
    ]

    orphan_counts = _query_all(
        engine,
        """
        SELECT
            (SELECT COUNT(*) FROM pokemon_schema.pokemon_types pt
             LEFT JOIN pokemon_schema.pokemons p ON p.pokemon_id = pt.pokemon_id
             LEFT JOIN pokemon_schema.types t ON t.type_id = pt.type_id
             WHERE p.pokemon_id IS NULL OR t.type_id IS NULL) AS type_orphans,
            (SELECT COUNT(*) FROM pokemon_schema.pokemon_moves pm
             LEFT JOIN pokemon_schema.pokemons p ON p.pokemon_id = pm.pokemon_id
             LEFT JOIN pokemon_schema.moves m ON m.move_id = pm.move_id
             WHERE p.pokemon_id IS NULL OR m.move_id IS NULL) AS move_orphans,
            (SELECT COUNT(*) FROM pokemon_schema.pokemon_abilities pa
             LEFT JOIN pokemon_schema.pokemons p ON p.pokemon_id = pa.pokemon_id
             LEFT JOIN pokemon_schema.abilities a ON a.ability_id = pa.ability_id
             WHERE p.pokemon_id IS NULL OR a.ability_id IS NULL) AS ability_orphans
        """,
    )
    assert dict(orphan_counts[0]) == {
        "type_orphans": 0,
        "move_orphans": 0,
        "ability_orphans": 0,
    }


def test_pipeline_run_loads_expected_data_into_real_postgres(
    postgres_database, pokeapi_payloads, monkeypatch
):
    _mock_pokeapi(monkeypatch, pokeapi_payloads)
    pipeline = _pipeline_for_single_pokemon()

    pipeline.run()

    _assert_expected_loaded_data(postgres_database["engine"])


def test_pipeline_run_is_idempotent_with_real_postgres(
    postgres_database, pokeapi_payloads, monkeypatch
):
    _mock_pokeapi(monkeypatch, pokeapi_payloads)
    pipeline = _pipeline_for_single_pokemon()

    pipeline.run()
    pipeline.run()

    _assert_expected_loaded_data(postgres_database["engine"])


def test_pipeline_stops_on_data_quality_error_without_loading_invalid_data(
    postgres_database, pokeapi_payloads, monkeypatch
):
    bad_pokemon = deepcopy(pokeapi_payloads["pokemon_1"])
    bad_pokemon["types"] = [{"type": {"name": "electric"}}]
    _mock_pokeapi(monkeypatch, pokeapi_payloads, pokemon_payload=bad_pokemon)
    pipeline = _pipeline_for_single_pokemon()

    with pytest.raises(DataQualityError):
        pipeline.run()

    assert _row_counts(postgres_database["engine"]) == {
        "types": 0,
        "moves": 0,
        "abilities": 0,
        "pokemons": 0,
        "pokemon_types": 0,
        "pokemon_moves": 0,
        "pokemon_abilities": 0,
    }


def test_load_all_rolls_back_transaction_on_real_constraint_error(postgres_database):
    logger = MagicMock()
    pipeline = PokemonPipeline.__new__(PokemonPipeline)
    pipeline.logger = logger
    pipeline.loader = Loader(logger)
    pipeline.validator = DataQualityValidator(logger)

    ref = {
        "types": pd.DataFrame({"type_id": [1], "type_name": ["grass"]}),
        "moves": pd.DataFrame({"move_id": [1], "move_name": ["tackle"]}),
        "abilities": pd.DataFrame({"ability_id": [1], "ability_name": ["overgrow"]}),
    }
    poke = {
        "specs_df": pd.DataFrame(
            {
                "pokemon_id": [1],
                "name": ["bulbasaur"],
                "base_experience": [64],
                "height": [7],
                "weight": [69],
                "hp": [45],
                "attack": [49],
                "defense": [49],
                "special_attack": [65],
                "special_defense": [65],
                "speed": [45],
            }
        )
    }
    transformed = {
        "ptypes": pd.DataFrame({"pokemon_id": [999], "type_id": [1]}),
        "pmoves": pd.DataFrame({"pokemon_id": [1], "move_id": [1]}),
        "pabilities": pd.DataFrame({"pokemon_id": [1], "ability_id": [1], "slot": [1]}),
    }

    with pytest.raises(LoadError):
        pipeline.load_all(transformed, ref, poke, postgres_database["engine"])

    assert _row_counts(postgres_database["engine"]) == {
        "types": 0,
        "moves": 0,
        "abilities": 0,
        "pokemons": 0,
        "pokemon_types": 0,
        "pokemon_moves": 0,
        "pokemon_abilities": 0,
    }
