from unittest.mock import MagicMock

import pandas as pd
import pytest

from etl.exceptions import ExtractError
from etl.extract import Extractor


def _pokemon_payload(pokemon_id=1):
    return {
        "id": pokemon_id,
        "name": "bulbasaur",
        "base_experience": 64,
        "height": 7,
        "weight": 69,
        "stats": [
            {"stat": {"name": "hp"}, "base_stat": 45},
            {"stat": {"name": "special-attack"}, "base_stat": 65},
            {"stat": {"name": "special-defense"}, "base_stat": 65},
        ],
        "abilities": [{"ability": {"name": "overgrow"}, "slot": 1}],
        "moves": [{"move": {"name": "tackle"}}],
        "types": [{"type": {"name": "grass"}}],
    }


def test_get_request_returns_json_on_success(monkeypatch):
    logger = MagicMock()
    response = MagicMock()
    response.json.return_value = {"count": 1, "results": []}
    monkeypatch.setattr("etl.extract.requests.get", MagicMock(return_value=response))

    result = Extractor(logger).get_request("https://example.test")

    # Successful responses are returned as JSON.
    assert result == {"count": 1, "results": []}
    response.raise_for_status.assert_called_once()


def test_get_request_retries_and_raises_extract_error(monkeypatch):
    logger = MagicMock()
    failed_response = MagicMock()
    failed_response.raise_for_status.side_effect = RuntimeError("server error")
    request_mock = MagicMock(return_value=failed_response)
    sleep_mock = MagicMock()
    monkeypatch.setattr("etl.extract.requests.get", request_mock)
    monkeypatch.setattr("etl.extract.time.sleep", sleep_mock)

    with pytest.raises(ExtractError):
        Extractor(logger).get_request("https://example.test", retries=3)

    # Failed requests are retried before raising.
    assert request_mock.call_count == 3
    assert sleep_mock.call_count == 2
    logger.exception.assert_called_once()


def test_extract_reference_tables_use_api_payload(monkeypatch):
    logger = MagicMock()
    extractor = Extractor(logger)
    extractor.get_request = MagicMock(
        return_value={
            "count": 2,
            "results": [{"name": "grass"}, {"name": "fire"}],
        }
    )

    result = extractor.extract_pokemon_types()

    # API list data is converted into a typed table.
    expected = pd.DataFrame({"type_id": [1, 2], "type_name": ["grass", "fire"]})
    pd.testing.assert_frame_equal(result, expected)


def test_extract_pokemons_builds_all_output_tables():
    logger = MagicMock()
    extractor = Extractor(logger)
    extractor.get_request = MagicMock(return_value=_pokemon_payload())

    result = extractor.extract_pokemons(1, 1)

    # Nested Pokemon data is flattened into separate tables.
    assert result["specs_df"].loc[0, "special_attack"] == 65
    assert result["specs_df"].loc[0, "special_defense"] == 65
    assert result["abilities_df"].to_dict("records") == [
        {"pokemon_id": 1, "ability_name": "overgrow", "slot": 1}
    ]
    assert result["moves_df"].to_dict("records") == [{"pokemon_id": 1, "move_name": "tackle"}]
    assert result["types_df"].to_dict("records") == [{"pokemon_id": 1, "type_name": "grass"}]


def test_extract_pokemons_skips_failed_pokemon():
    logger = MagicMock()
    extractor = Extractor(logger)
    extractor.get_request = MagicMock(side_effect=[ExtractError("boom"), _pokemon_payload(2)])

    result = extractor.extract_pokemons(1, 2)

    # Failed Pokemon IDs do not stop the full extraction.
    assert result["specs_df"]["pokemon_id"].tolist() == [2]
    logger.error.assert_called_once()
