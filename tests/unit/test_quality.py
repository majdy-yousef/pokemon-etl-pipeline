from unittest.mock import MagicMock

import pandas as pd
import pytest

from etl.exceptions import DataQualityError
from etl.quality import DataQualityValidator


def test_validate_extracted_data_accepts_required_columns(extracted_data):
    logger = MagicMock()
    validator = DataQualityValidator(logger)
    ref, poke = extracted_data

    validator.validate_extracted_data(ref, poke)

    # Valid extracted tables pass the quality gate.
    logger.info.assert_called_with("Data quality check passed for extracted data.")


def test_validate_extracted_data_rejects_missing_columns(extracted_data):
    validator = DataQualityValidator(MagicMock())
    ref, poke = extracted_data
    ref["types"] = pd.DataFrame({"type_id": [1]})

    with pytest.raises(DataQualityError):
        validator.validate_extracted_data(ref, poke)


def test_validate_transformed_data_rejects_null_foreign_keys():
    validator = DataQualityValidator(MagicMock())
    transformed = {
        "ptypes": pd.DataFrame({"pokemon_id": [1], "type_id": [None]}),
        "pmoves": pd.DataFrame({"pokemon_id": [1], "move_id": [1]}),
        "pabilities": pd.DataFrame({"pokemon_id": [1], "ability_id": [1]}),
    }

    with pytest.raises(DataQualityError):
        validator.validate_transformed_data(transformed)


def test_validate_loaded_row_counts_rejects_lower_actual_count():
    validator = DataQualityValidator(MagicMock())

    with pytest.raises(DataQualityError):
        validator.validate_loaded_row_counts({"pokemons": 0}, {"pokemons": 1})
