from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import MetaData
import pandas as pd
from etl.exceptions import LoadError

class Loader:
    def __init__(self, logger):
        self.logger = logger

    def safe_insert(self, conn, table_name, df:pd.DataFrame, engine):
        """
        Safely inserts DataFrame records into a PostgreSQL table using SQLAlchemy.
        If duplicate records exist (based on unique constraints), they are ignored.

        Args:
            conn: Active SQLAlchemy database connection.
            table_name (str): Name of the target database table.
            df (pd.DataFrame): DataFrame containing the data to insert.
            engine: SQLAlchemy engine object used for metadata reflection.

        Returns:
            None
        """
        try:
            # Reflect the database schema and get the target table
            metadata = MetaData()
            metadata.reflect(bind=engine)
            table = metadata.tables[table_name]

            # Build and execute an INSERT statement that skips duplicates if they exist
            stmt = insert(table).values(df.to_dict(orient="records"))
            stmt = stmt.on_conflict_do_nothing()
            conn.execute(stmt)

        except Exception as e:
            self.logger.exception(f"Load error while inserting into '{table_name}':{e}")
            raise LoadError(f"Failed to insert data into table '{table_name}'") from e