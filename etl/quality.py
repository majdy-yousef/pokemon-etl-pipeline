import pandas as pd

from etl.exceptions import DataQualityError


class DataQualityValidator:
    def __init__(self, logger):
        self.logger = logger

    @staticmethod
    def require_columns(df: pd.DataFrame, table_name: str, columns: set[str]) -> None:
        missing_columns = columns - set(df.columns)
        if missing_columns:
            # Missing columns break downstream joins or inserts.
            raise DataQualityError(
                f"{table_name} is missing required columns: {sorted(missing_columns)}"
            )

    def require_not_null(self, df: pd.DataFrame, table_name: str, columns: set[str]) -> None:
        self.require_columns(df, table_name, columns)
        null_columns = [column for column in columns if df[column].isna().any()]
        if null_columns:
            # Null foreign keys indicate failed mappings.
            raise DataQualityError(
                f"{table_name} contains null values in required columns: {null_columns}"
            )

    def validate_extracted_data(self, ref: dict, poke: dict) -> None:
        required_columns = {
            "types": {"type_id", "type_name"},
            "moves": {"move_id", "move_name"},
            "abilities": {"ability_id", "ability_name"},
            "specs_df": {"pokemon_id", "name", "height", "weight"},
            "types_df": {"pokemon_id", "type_name"},
            "moves_df": {"pokemon_id", "move_name"},
            "abilities_df": {"pokemon_id", "ability_name", "slot"},
        }

        for table_name in ("types", "moves", "abilities"):
            self.require_columns(ref[table_name], table_name, required_columns[table_name])

        for table_name in ("specs_df", "types_df", "moves_df", "abilities_df"):
            self.require_columns(poke[table_name], table_name, required_columns[table_name])

        self.logger.info("Data quality check passed for extracted data.")

    def validate_transformed_data(self, transformed: dict) -> None:
        required_foreign_keys = {
            "ptypes": {"pokemon_id", "type_id"},
            "pmoves": {"pokemon_id", "move_id"},
            "pabilities": {"pokemon_id", "ability_id"},
        }

        for table_name, columns in required_foreign_keys.items():
            self.require_not_null(transformed[table_name], table_name, columns)

        self.logger.info("Data quality check passed for transformed foreign keys.")

    def validate_loaded_row_counts(self, actual_counts: dict, expected_counts: dict) -> None:
        for table_name, expected_count in expected_counts.items():
            actual_count = actual_counts[table_name]
            if actual_count < expected_count:
                # A lower database count means rows were not loaded as expected.
                raise DataQualityError(
                    f"{table_name} row count is {actual_count}, expected at least {expected_count}"
                )

        self.logger.info("Data quality check passed for loaded row counts.")
