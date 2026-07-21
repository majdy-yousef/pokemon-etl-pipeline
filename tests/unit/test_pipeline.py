from unittest.mock import MagicMock

import pandas as pd

from etl.pipeline import PokemonPipeline


def _pipeline_without_init():
    pipeline = PokemonPipeline.__new__(PokemonPipeline)
    pipeline.logger = MagicMock()
    pipeline.extractor = MagicMock()
    pipeline.transformer = MagicMock()
    pipeline.loader = MagicMock()
    pipeline.validator = MagicMock()
    pipeline.config = {
        "pokemon_ids": {"start_pokemon_id": 1, "end_pokemon_id": 2},
        "databank": {
            "username": "ash",
            "password": "secret",
            "host": "localhost",
            "port": 5432,
            "databank_name": "pokemon",
            "schema": "pokemon_schema",
        },
    }
    return pipeline


def test_extract_reference_data_calls_all_reference_extractors():
    pipeline = _pipeline_without_init()
    pipeline.extractor.extract_pokemon_types.return_value = "types"
    pipeline.extractor.extract_pokemon_moves.return_value = "moves"
    pipeline.extractor.extract_pokemon_abilities.return_value = "abilities"

    result = pipeline.extract_reference_data()

    # Reference extraction is delegated to the extractor.
    assert result == {"types": "types", "moves": "moves", "abilities": "abilities"}


def test_extract_pokemon_data_uses_configured_id_range():
    pipeline = _pipeline_without_init()
    pipeline.extractor.extract_pokemons.return_value = {"specs_df": pd.DataFrame()}

    result = pipeline.extract_pokemon_data()

    # The configured Pokemon ID range is passed through.
    pipeline.extractor.extract_pokemons.assert_called_once_with(1, 2)
    assert "specs_df" in result


def test_transform_all_maps_each_relation_and_validates_result():
    pipeline = _pipeline_without_init()
    pipeline.transformer.map.side_effect = ["ptypes", "pmoves", "pabilities"]
    ref = {"types": "types_ref", "moves": "moves_ref", "abilities": "abilities_ref"}
    poke = {"types_df": "types_df", "moves_df": "moves_df", "abilities_df": "abilities_df"}

    result = pipeline.transform_all(ref, poke)

    # Each relation is mapped with its matching lookup key.
    assert result == {"ptypes": "ptypes", "pmoves": "pmoves", "pabilities": "pabilities"}
    pipeline.transformer.map.assert_any_call("types_df", "types_ref", "type_name")
    pipeline.transformer.map.assert_any_call("moves_df", "moves_ref", "move_name")
    pipeline.transformer.map.assert_any_call("abilities_df", "abilities_ref", "ability_name")
    pipeline.validator.validate_transformed_data.assert_called_once_with(result)


def test_load_all_inserts_tables_and_validates_row_counts(load_all_inputs):
    pipeline = _pipeline_without_init()
    transformed, ref, poke, engine = load_all_inputs
    pipeline.loader.count_rows.return_value = 1

    pipeline.load_all(transformed, ref, poke, engine)

    # Tables are loaded in dependency order.
    expected_tables = [call.args[1] for call in pipeline.loader.safe_insert.call_args_list]
    assert expected_tables == [
        "types",
        "moves",
        "abilities",
        "pokemons",
        "pokemon_types",
        "pokemon_moves",
        "pokemon_abilities",
    ]
    pipeline.validator.validate_loaded_row_counts.assert_called_once()
