from unittest.mock import MagicMock

import pandas as pd
import pytest

from etl.exceptions import LoadError
from etl.load import Loader


def test_safe_insert_executes_insert_statement(monkeypatch):
    logger = MagicMock()
    conn = MagicMock()
    engine = MagicMock()
    table = MagicMock()
    metadata = MagicMock()
    metadata.tables = {"types": table}
    stmt = MagicMock()
    stmt.values.return_value = stmt
    stmt.on_conflict_do_nothing.return_value = "final statement"
    insert_mock = MagicMock(return_value=stmt)
    metadata_class = MagicMock(return_value=metadata)
    monkeypatch.setattr("etl.load.MetaData", metadata_class)
    monkeypatch.setattr("etl.load.insert", insert_mock)

    Loader(logger).safe_insert(conn, "types", pd.DataFrame({"type_id": [1]}), engine)

    # The loader reflects metadata and executes an upsert-like insert.
    metadata.reflect.assert_called_once_with(bind=engine)
    insert_mock.assert_called_once_with(table)
    stmt.values.assert_called_once_with([{"type_id": 1}])
    stmt.on_conflict_do_nothing.assert_called_once()
    conn.execute.assert_called_once_with("final statement")


def test_safe_insert_raises_load_error_on_failure(monkeypatch):
    logger = MagicMock()
    metadata = MagicMock()
    metadata.reflect.side_effect = RuntimeError("database unavailable")
    monkeypatch.setattr("etl.load.MetaData", MagicMock(return_value=metadata))

    with pytest.raises(LoadError):
        Loader(logger).safe_insert(
            MagicMock(),
            "types",
            pd.DataFrame({"type_id": [1]}),
            MagicMock(),
        )

    # Database failures are wrapped for callers.
    logger.exception.assert_called_once()
