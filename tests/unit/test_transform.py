from unittest.mock import MagicMock

import pandas as pd
import pytest

from etl.exceptions import TransformError
from etl.transform import Transformer


def test_map_replaces_text_key_with_reference_id():
    logger = MagicMock()
    target_df = pd.DataFrame({"pokemon_id": [1], "type_name": ["grass"]})
    reference_df = pd.DataFrame({"type_id": [12], "type_name": ["grass"]})

    result = Transformer(logger).map(target_df, reference_df, "type_name")

    # The lookup name is removed after the join.
    assert result.to_dict("records") == [{"pokemon_id": 1, "type_id": 12}]


def test_map_raises_transform_error_for_invalid_key():
    logger = MagicMock()
    target_df = pd.DataFrame({"pokemon_id": [1]})
    reference_df = pd.DataFrame({"type_id": [12]})

    with pytest.raises(TransformError):
        Transformer(logger).map(target_df, reference_df, "type_name")

    # Transformation errors are logged once.
    logger.exception.assert_called_once()
