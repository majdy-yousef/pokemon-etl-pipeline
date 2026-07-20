import os

import yaml

from etl.exceptions import ConfigError


class Config:
    def __init__(self, logger, config_file: str):
        self.logger = logger
        self.config_file = config_file

    def load(self) -> dict:
        """
        Loads the configuration settings from the 'config.yml' file.

        Returns:
            dict: The loaded configuration data.

        Raises:
            Exception: If the file cannot be read or parsed.
        """
        try:
            with open(self.config_file, "r") as file:
                conf = yaml.safe_load(file)
            self._apply_env_overrides(conf)
            return conf

        except Exception as e:
            self.logger.exception(f"Config Error while loading configuration: {e}")
            raise ConfigError("Failed to load the config file") from e

    @staticmethod
    def _apply_env_overrides(conf: dict) -> None:
        """
        Overrides database configuration with environment variables.

        This keeps secrets such as database passwords out of committed files while
        still allowing non-sensitive defaults to live in config.yml.
        """
        databank = conf.setdefault("databank", {})
        env_mapping = {
            "databank_name": "POSTGRES_DB",
            "schema": "POSTGRES_SCHEMA",
            "username": "POSTGRES_USER",
            "password": "POSTGRES_PASSWORD",
            "host": "POSTGRES_HOST",
            "port": "POSTGRES_PORT",
        }

        for config_key, env_key in env_mapping.items():
            env_value = os.getenv(env_key)
            if env_value:
                databank[config_key] = int(env_value) if config_key == "port" else env_value
