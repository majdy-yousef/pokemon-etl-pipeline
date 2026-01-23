import yaml
from etl.exceptions import ConfigError

class Config:
    def __init__(self, logger, config_file:str):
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
            return conf

        except Exception as e:
            self.logger.exception(f"Config Error while loading configuration: {e}")
            raise ConfigError(f"Failed to load the config file") from e