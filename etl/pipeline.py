from sqlalchemy import create_engine

from etl.config import Config
from etl.extract import Extractor
from etl.load import Loader
from etl.logging_utils import Logger
from etl.quality import DataQualityValidator
from etl.transform import Transformer


class PokemonPipeline:
    def __init__(self):
        self.config_file = "config/config.yml"
        self.log_file = "logs/log.log"
        self.logger = Logger(name="PokemonETL", log_file=self.log_file)
        self.config = Config(self.logger, self.config_file).load()
        self.extractor = Extractor(self.logger)
        self.transformer = Transformer(self.logger)
        self.loader = Loader(self.logger)
        self.validator = DataQualityValidator(self.logger)

    def extract_reference_data(self):
        """
        Extracts all static Pokémon reference datasets (types, moves, abilities)
        using the Extractor module.

        Returns:
            dict: DataFrames for types, moves, and abilities.
        """

        # Fetch reference tables from the API and return them.
        return {
            "types": self.extractor.extract_pokemon_types(),
            "moves": self.extractor.extract_pokemon_moves(),
            "abilities": self.extractor.extract_pokemon_abilities(),
        }

    def extract_pokemon_data(self):
        """
        Extracts Pokémon data for the configured ID range using the Extractor
        and returns all fetched Pokémon datasets.
        """

        # Read Pokémon ID range from the configuration.
        pids = self.config["pokemon_ids"]
        start_id = pids["start_pokemon_id"]
        end_id = pids["end_pokemon_id"]

        # Extract all Pokémon datasets for the configured ID range.
        pokemon_data = self.extractor.extract_pokemons(start_id, end_id)

        return pokemon_data

    def transform_all(self, ref, poke) -> dict:
        """
        Applies all mapping transformations to Pokémon data by linking
        types, moves, and abilities to their corresponding reference IDs.
        """
        # Log the start of the transformation phase.
        self.logger.info("Transform the data")

        # Map relationship tables and validate that foreign keys were resolved.
        transformed = {
            "ptypes": self.transformer.map(poke["types_df"], ref["types"], "type_name"),
            "pmoves": self.transformer.map(poke["moves_df"], ref["moves"], "move_name"),
            "pabilities": self.transformer.map(
                poke["abilities_df"], ref["abilities"], "ability_name"
            ),
        }
        self.validator.validate_transformed_data(transformed)
        return transformed

    def load_all(self, transformed, ref, poke, engine):
        """
        Loads reference data, transformed datasets, and Pokémon records into
        the PostgreSQL database using safe insert operations.
        """

        # Log the start of the loading phase.
        self.logger.info("Insert data into the databank")

        with engine.begin() as conn:
            # Insert reference tables.
            self.loader.safe_insert(conn, "types", ref["types"], engine)
            self.loader.safe_insert(conn, "moves", ref["moves"], engine)
            self.loader.safe_insert(conn, "abilities", ref["abilities"], engine)

            # Insert Pokémon specification table.
            self.loader.safe_insert(conn, "pokemons", poke["specs_df"], engine)

            # Insert relational mapping tables.
            self.loader.safe_insert(conn, "pokemon_types", transformed["ptypes"], engine)
            self.loader.safe_insert(conn, "pokemon_moves", transformed["pmoves"], engine)
            self.loader.safe_insert(conn, "pokemon_abilities", transformed["pabilities"], engine)

            expected_counts = {
                "types": len(ref["types"]),
                "moves": len(ref["moves"]),
                "abilities": len(ref["abilities"]),
                "pokemons": len(poke["specs_df"]),
                "pokemon_types": len(transformed["ptypes"]),
                "pokemon_moves": len(transformed["pmoves"]),
                "pokemon_abilities": len(transformed["pabilities"]),
            }
            actual_counts = {
                table_name: self.loader.count_rows(conn, table_name, engine)
                for table_name in expected_counts
            }
            self.validator.validate_loaded_row_counts(actual_counts, expected_counts)

        # Log successful transaction commit.
        self.logger.info("All data inserted successfully (transaction committed).")

    def run(self):
        """
        Executes the full ETL pipeline: extracts data, transforms it,
        and loads all results into the PostgreSQL database.
        """
        try:
            # Load database connection settings from the configuration.
            db = self.config["databank"]

            # Create the SQLAlchemy engine with the correct schema search path.
            engine = create_engine(
                f"postgresql+psycopg2://{db['username']}:{db['password']}@{db['host']}:{db['port']}/{db['databank_name']}",
                connect_args={"options": f"-csearch_path={db['schema']}"},
            )

            # Extract reference tables (types, moves, abilities).
            ref = self.extract_reference_data()

            # Extract Pokémon specifications and relational attributes.
            poke = self.extract_pokemon_data()

            # Validate required extracted columns before transformation.
            self.validator.validate_extracted_data(ref, poke)

            # Transform data by mapping foreign keys and enriching tables.
            transformed = self.transform_all(ref, poke)

            # Load all transformed and raw reference data into the database.
            self.load_all(transformed, ref, poke, engine)

            # Log success message including ID range.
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


if __name__ == "__main__":
    pokemon_pipeline = PokemonPipeline()
    pokemon_pipeline.run()
