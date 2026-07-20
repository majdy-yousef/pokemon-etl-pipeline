import pandas as pd

from etl.exceptions import TransformError


class Transformer:
    def __init__(self, logger):
        self.logger = logger

    def map(self, target_df: pd.DataFrame, reference_df: pd.DataFrame, key: str) -> pd.DataFrame:
        """
        Maps (joins) two DataFrames based on a shared key column.

        Args:
            target_df (pd.DataFrame): The main DataFrame to be enriched.
            reference_df (pd.DataFrame): The reference DataFrame containing lookup values.
            key (str): The column name used for joining both DataFrames.

        Returns:
            pd.DataFrame: A merged DataFrame with the key column replaced by the mapped values.

        Raises:
            TransformError: If the merge fails due to missing keys, invalid columns,
                    or any unexpected transformation issue.
        """
        try:
            merged = target_df.merge(reference_df, left_on=key, right_on=key, how="left")
            merged = merged.drop(columns=[key])
            return merged
        except Exception as e:
            self.logger.exception(f"Transform error during mapping using key '{key}': {e}")
            raise TransformError(f"Failed to map DataFrames using key '{key}'") from e
