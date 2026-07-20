class ExtractError(Exception):
    """Raised when data extraction from the API fails."""

    pass


class TransformError(Exception):
    """Raised when a transformation or mapping operation fails."""

    pass


class LoadError(Exception):
    """Raised when loading data into the database fails."""

    pass


class ConfigError(Exception):
    """Raised when the configuration file is missing, invalid, or cannot be loaded."""

    pass


class DataQualityError(Exception):
    """Raised when extracted, transformed, or loaded data fails validation."""

    pass
