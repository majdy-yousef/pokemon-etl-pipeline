from etl.logging_utils import Logger
from etl.config import Config
from etl.extract import Extractor
from etl.transform import Transformer
from etl.load import Loader
from sqlalchemy import create_engine

class PokemonPipeline:
    def __init__(self):
        self.config_file = "config/config.yml"
        self.log_file = "logs/log.log"
        self.logger = Logger(name="PokemonETL", log_file=self.log_file)
        self.config = Config(self.logger, self.config_file).load()
        self.extractor = Extractor(self.logger)
        self.transformer = Transformer(self.logger)
        self.loader = Loader(self.logger)

    def extract_reference_data(self):
        """
        Extracts all static Pokémon reference datasets (types, moves, abilities)
        using the Extractor module.

        Returns:
            dict: DataFrames for types, moves, and abilities.
        """

        # Fetch reference tables from the API and return them
        return {
            "types": self.extractor.extract_pokemon_types(),
            "moves": self.extractor.extract_pokemon_moves(),
            "abilities": self.extractor.extract_pokemon_abilities()
        }

    def extract_pokemon_data(self):
        """
        Extracts Pokémon data for the configured ID range using the Extractor
        and returns all fetched Pokémon datasets.

        Returns:
            dict: A dictionary containing four pandas DataFrames:
                - "specs_df": Pokémon specifications and stats
                - "abilities_df": Pokémon abilities
                - "moves_df": Pokémon moves
                - "types_df": Pokémon types
        """

        # Read Pokémon ID range from the configuration
        pids = self.config["pokemon_ids"]
        start_id = pids["start_pokemon_id"]
        end_id = pids["end_pokemon_id"]

        # Extract all Pokémon datasets for the configured ID range
        pokemon_data = self.extractor.extract_pokemons(start_id, end_id)

        return pokemon_data

    def transform_all(self, ref, poke) -> dict:
        """
        Applies all mapping transformations to Pokémon data by linking
        types, moves, and abilities to their corresponding reference IDs.

        Returns:
            dict: Contains mapped datasets for types, moves, and abilities.
        """
        # Log the start of the transformation phase
        self.logger.info("Transform the data")

        # Return all mapped datasets for types, moves, and abilities
        return {
            "ptypes": self.transformer.map(poke["types_df"], ref["types"], "type_name"),
            "pmoves": self.transformer.map(poke["moves_df"], ref["moves"], "move_name"),
            "pabilities": self.transformer.map(poke["abilities_df"], ref["abilities"], "ability_name")
        }

    def load_all(self, transformed, ref, poke, engine):
        """
        Loads reference data, transformed datasets, and Pokémon records into
        the PostgreSQL database using safe insert operations.

        Returns:
            None
        """

        # Log the start of the loading phase
        self.logger.info("Insert data into the databank")

        with engine.begin() as conn:
            # Insert reference  tables
            self.loader.safe_insert(conn, "types", ref["types"], engine)
            self.loader.safe_insert(conn, "moves", ref["moves"], engine)
            self.loader.safe_insert(conn, "abilities", ref["abilities"], engine)

            # Insert Pokémon specification table
            self.loader.safe_insert(conn, "pokemons", poke["specs_df"], engine)

            # Insert relational mapping tables
            self.loader.safe_insert(conn, "pokemon_types", transformed["ptypes"], engine)
            self.loader.safe_insert(conn, "pokemon_moves", transformed["pmoves"], engine)
            self.loader.safe_insert(conn, "pokemon_abilities", transformed["pabilities"], engine)

        # Log successful transaction commit
        self.logger.info("All data inserted successfully (transaction committed).")

    def run(self):
        """
        Executes the full ETL pipeline: extracts data, transforms it,
        and loads all results into the PostgreSQL database. Logs both
        success and any pipeline-wide errors.

        Returns:
            None

        Raises:
            Exception: Re-raises any pipeline-wide error after logging it.
        """
        try:
            # Load database connection settings from the configuration
            db = self.config["databank"]

            # Create the SQLAlchemy engine with the correct schema search path
            engine = create_engine(
                f"postgresql+psycopg2://{db['username']}:{db['password']}@{db['host']}:{db['port']}/{db['databank_name']}",
                connect_args={"options": f"-csearch_path={db['schema']}"}
            )

            # ---- ETL Pipeline Steps ----

            # Extract reference tables (types, moves, abilities)
            ref = self.extract_reference_data()

            # Extract Pokémon specifications and relational attributes
            poke = self.extract_pokemon_data()

            # Transform data by mapping foreign keys and enriching tables
            transformed = self.transform_all(ref, poke)

            # Load all transformed and raw reference data into the database
            self.load_all(transformed, ref, poke, engine)

            # Log success message including ID range
            start_id = self.config["pokemon_ids"]["start_pokemon_id"]
            end_id = self.config["pokemon_ids"]["end_pokemon_id"]
            self.logger.info(
                f"Pokémon ETL pipeline finished successfully for IDs {start_id}-{end_id}."
            )

        except Exception as e:
            self.logger.exception(f"Pipeline error: {e}")
            raise

        finally:
            self.logger.separator()


if __name__ == '__main__':
    pokemon_pipeline = PokemonPipeline()
    pokemon_pipeline.run()