from unittest.mock import MagicMock

import pytest

from etl.config import Config
from etl.exceptions import ConfigError


def test_load_reads_yaml_and_applies_env_overrides(tmp_path, monkeypatch):
    logger = MagicMock()
    config_file = tmp_path / "config.yml"
    config_file.write_text(
        """
databank:
  databank_name: pokemon_db
  schema: pokemon_schema
  username: null
  password: null
  host: postgres_db
  port: 5432
pokemon_ids:
  start_pokemon_id: 1
  end_pokemon_id: 20
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("POSTGRES_USER", "ash")
    monkeypatch.setenv("POSTGRES_PASSWORD", "pikachu")
    monkeypatch.setenv("POSTGRES_PORT", "15432")

    config = Config(logger, str(config_file)).load()

    # Environment variables override database values.
    assert config["databank"]["username"] == "ash"
    assert config["databank"]["password"] == "pikachu"
    assert config["databank"]["port"] == 15432
    assert config["pokemon_ids"]["end_pokemon_id"] == 20


def test_load_raises_config_error_when_file_cannot_be_loaded(tmp_path):
    logger = MagicMock()
    missing_file = tmp_path / "missing.yml"

    with pytest.raises(ConfigError):
        Config(logger, str(missing_file)).load()

    # The original error is logged for debugging.
    logger.exception.assert_called_once()
