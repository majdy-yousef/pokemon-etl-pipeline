import pandas as pd
from sqlalchemy import MetaData, func, select
from sqlalchemy.dialects.postgresql import insert

from etl.exceptions import LoadError


class Loader:
    def __init__(self, logger):
        self.logger = logger

    def safe_insert(self, conn, table_name, df: pd.DataFrame, engine):
        """
        Safely inserts DataFrame records into a PostgreSQL table using SQLAlchemy.
        If duplicate records exist because of primary keys or unique constraints,
        they are ignored.
        """
        try:
            if df.empty:
                # Empty batches are valid no-op loads.
                self.logger.warning(f"No rows to insert into '{table_name}'.")
                return

            # Reflect the database schema and get the target table.
            metadata = MetaData()
            metadata.reflect(bind=engine)
            table = metadata.tables[table_name]

            # Skip rows that conflict with primary or unique constraints.
            stmt = insert(table).values(df.to_dict(orient="records"))
            stmt = stmt.on_conflict_do_nothing()
            conn.execute(stmt)

        except Exception as e:
            self.logger.exception(f"Load error while inserting into '{table_name}':{e}")
            raise LoadError(f"Failed to insert data into table '{table_name}'") from e

    def count_rows(self, conn, table_name: str, engine) -> int:
        """
        Counts rows in a table after loading for basic load validation.
        """
        try:
            # Reflect the target table and count persisted rows.
            metadata = MetaData()
            metadata.reflect(bind=engine)
            table = metadata.tables[table_name]
            return conn.execute(select(func.count()).select_from(table)).scalar_one()

        except Exception as e:
            self.logger.exception(f"Load validation error while counting '{table_name}':{e}")
            raise LoadError(f"Failed to count rows in table '{table_name}'") from e
