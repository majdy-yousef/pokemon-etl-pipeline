from unittest.mock import MagicMock

import pandas as pd

from etl.config import Config
from etl.extract import Extractor
from etl.load import Loader
from etl.pipeline import PokemonPipeline
from etl.quality import DataQualityValidator
from etl.transform import Transformer


def _pokemon_payload():
    return {
        "id": 1,
        "name": "bulbasaur",
        "base_experience": 64,
        "height": 7,
        "weight": 69,
        "stats": [
            {"stat": {"name": "hp"}, "base_stat": 45},
            {"stat": {"name": "attack"}, "base_stat": 49},
            {"stat": {"name": "defense"}, "base_stat": 49},
            {"stat": {"name": "special-attack"}, "base_stat": 65},
            {"stat": {"name": "special-defense"}, "base_stat": 65},
            {"stat": {"name": "speed"}, "base_stat": 45},
        ],
        "abilities": [{"ability": {"name": "overgrow"}, "slot": 1}],
        "moves": [{"move": {"name": "tackle"}}],
        "types": [{"type": {"name": "grass"}}],
    }


def _api_payload_for(url):
    if "/type/" in url:
        return {"count": 1, "results": [{"name": "grass"}]}
    if "/move/" in url:
        return {"count": 1, "results": [{"name": "tackle"}]}
    if "/ability/" in url:
        return {"count": 1, "results": [{"name": "overgrow"}]}
    if "/pokemon/1" in url:
        return _pokemon_payload()
    raise AssertionError(f"Unexpected URL: {url}")


def test_config_extract_transform_and_quality_work_together(tmp_path, monkeypatch):
    logger = MagicMock()
    config_file = tmp_path / "config.yml"
    config_file.write_text(
        """
databank:
  databank_name: pokemon_db
  schema: pokemon_schema
  username: ash
  password: pikachu
  host: localhost
  port: 5432
pokemon_ids:
  start_pokemon_id: 1
  end_pokemon_id: 1
""",
        encoding="utf-8",
    )
    monkeypatch.setattr("etl.extract.requests.get", MagicMock())

    config = Config(logger, str(config_file)).load()
    extractor = Extractor(logger)
    transformer = Transformer(logger)
    validator = DataQualityValidator(logger)
    extractor.get_request = MagicMock(side_effect=_api_payload_for)

    ref = {
        "types": extractor.extract_pokemon_types(),
        "moves": extractor.extract_pokemon_moves(),
        "abilities": extractor.extract_pokemon_abilities(),
    }
    poke = extractor.extract_pokemons(
        config["pokemon_ids"]["start_pokemon_id"],
        config["pokemon_ids"]["end_pokemon_id"],
    )
    validator.validate_extracted_data(ref, poke)
    transformed = {
        "ptypes": transformer.map(poke["types_df"], ref["types"], "type_name"),
        "pmoves": transformer.map(poke["moves_df"], ref["moves"], "move_name"),
        "pabilities": transformer.map(poke["abilities_df"], ref["abilities"], "ability_name"),
    }
    validator.validate_transformed_data(transformed)

    # Extracted names are mapped to reference IDs.
    assert transformed["ptypes"].to_dict("records") == [{"pokemon_id": 1, "type_id": 1}]
    assert transformed["pmoves"].to_dict("records") == [{"pokemon_id": 1, "move_id": 1}]
    assert transformed["pabilities"].to_dict("records") == [
        {"pokemon_id": 1, "slot": 1, "ability_id": 1}
    ]


def test_pipeline_run_orchestrates_extract_transform_quality_and_load(monkeypatch):
    logger = MagicMock()
    pipeline = PokemonPipeline.__new__(PokemonPipeline)
    pipeline.logger = logger
    pipeline.config = {
        "databank": {
            "databank_name": "pokemon_db",
            "schema": "pokemon_schema",
            "username": "ash",
            "password": "pikachu",
            "host": "localhost",
            "port": 5432,
        },
        "pokemon_ids": {"start_pokemon_id": 1, "end_pokemon_id": 1},
    }
    pipeline.extractor = Extractor(logger)
    pipeline.transformer = Transformer(logger)
    pipeline.loader = Loader(logger)
    pipeline.validator = DataQualityValidator(logger)
    pipeline.extractor.get_request = MagicMock(side_effect=_api_payload_for)
    pipeline.loader.safe_insert = MagicMock()
    pipeline.loader.count_rows = MagicMock(return_value=1)
    engine = MagicMock()
    conn = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    create_engine_mock = MagicMock(return_value=engine)
    monkeypatch.setattr("etl.pipeline.create_engine", create_engine_mock)

    pipeline.run()

    # The full pipeline reaches the load boundary once per table.
    loaded_tables = [call.args[1] for call in pipeline.loader.safe_insert.call_args_list]
    assert loaded_tables == [
        "types",
        "moves",
        "abilities",
        "pokemons",
        "pokemon_types",
        "pokemon_moves",
        "pokemon_abilities",
    ]
    assert pipeline.loader.count_rows.call_count == 7
    assert create_engine_mock.call_args.kwargs == {
        "connect_args": {"options": "-csearch_path=pokemon_schema"}
    }
    logger.separator.assert_called_once()


def test_load_all_passes_dataframes_to_loader_in_order():
    logger = MagicMock()
    pipeline = PokemonPipeline.__new__(PokemonPipeline)
    pipeline.logger = logger
    pipeline.loader = MagicMock()
    pipeline.validator = DataQualityValidator(logger)
    pipeline.loader.count_rows.return_value = 1
    engine = MagicMock()
    conn = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    ref = {
        "types": pd.DataFrame({"type_id": [1], "type_name": ["grass"]}),
        "moves": pd.DataFrame({"move_id": [1], "move_name": ["tackle"]}),
        "abilities": pd.DataFrame({"ability_id": [1], "ability_name": ["overgrow"]}),
    }
    poke = {"specs_df": pd.DataFrame({"pokemon_id": [1], "name": ["bulbasaur"]})}
    transformed = {
        "ptypes": pd.DataFrame({"pokemon_id": [1], "type_id": [1]}),
        "pmoves": pd.DataFrame({"pokemon_id": [1], "move_id": [1]}),
        "pabilities": pd.DataFrame({"pokemon_id": [1], "ability_id": [1], "slot": [1]}),
    }

    pipeline.load_all(transformed, ref, poke, engine)

    # The loader receives the shared transaction connection.
    assert all(call.args[0] is conn for call in pipeline.loader.safe_insert.call_args_list)
    assert [call.args[1] for call in pipeline.loader.safe_insert.call_args_list] == [
        "types",
        "moves",
        "abilities",
        "pokemons",
        "pokemon_types",
        "pokemon_moves",
        "pokemon_abilities",
    ]
