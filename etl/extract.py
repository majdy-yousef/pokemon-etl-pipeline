import time

import pandas as pd
import requests

from etl.exceptions import ExtractError


class Extractor:
    def __init__(self, logger):
        self.logger = logger

    def get_request(self, url: str, retries: int = 3):
        """
        Sends an HTTP GET request with retry and exponential backoff.
        Handles temporary API errors and raises ExtractError only if all
        attempts fail.

        Args:
            url (str): The URL to send the GET request to.
            retries (int): Number of retry attempts before failing the request.

        Returns:
            dict: The JSON data returned by the API.

        Raises:
            ExtractError: Raised when all retries fail.
        """

        # Try the request multiple times (retry mechanism)
        for attempt in range(1, retries + 1):
            try:
                # Send request with timeout to prevent hanging connections
                res = requests.get(url, timeout=10)

                # Raise error for non-2xx responses (e.g. 500)
                res.raise_for_status()

                # Return JSON response on success
                return res.json()

            except Exception as e:
                # If last retry attempt fails then log and raise ExtractError
                if attempt == retries:
                    self.logger.exception(f"Extract error after {retries} attempts: {e}")
                    raise ExtractError(f"Failed to fetch API resource: {url}") from e

                # Log retry attempt (not final failure)
                self.logger.warning(
                    f"Request failed (attempt {attempt}/{retries}) for URL: {url}. Retrying..."
                )

                # Exponential backoff (wait longer with each retry)
                time.sleep(2 * attempt)

        # Should never be reached, but added for safety
        return None

    def extract_pokemon_types(self) -> pd.DataFrame:
        """
        Extracts all Pokémon types from the PokeAPI.

        Returns:
            pd.DataFrame: A DataFrame containing Pokémon type IDs and names.

        Raises:
            ExtractError: If the API request fails or the response cannot be processed.
        """
        try:
            # Endpoint for retrieving all Pokémon types
            url = "https://pokeapi.co/api/v2/type/?offset=0&limit=10000"

            # Fetch JSON data then convert API response into a structured DataFrame
            data = self.get_request(url)

            return pd.DataFrame(
                {
                    "type_id": list(range(1, data["count"] + 1)),
                    "type_name": [t["name"] for t in data["results"]],
                }
            )

        except Exception as e:
            # Log unexpected parsing/format issues and wrap in ExtractError
            self.logger.exception(f"Extract error: {e}")
            raise ExtractError("Failed to extract Pokémon types") from e

    def extract_pokemon_moves(self) -> pd.DataFrame:
        """
        Extracts all Pokémon moves from the PokeAPI.

        Returns:
            pd.DataFrame: A DataFrame containing Pokémon moves IDs and names.

        Raises:
            requests.RequestException: If the API request fails.
        """
        try:
            # Endpoint for retrieving all Pokémon moves
            url = "https://pokeapi.co/api/v2/move/?offset=0&limit=10000"

            # Fetch JSON data then convert API response into a structured DataFrame
            data = self.get_request(url)

            return pd.DataFrame(
                {
                    "move_id": list(range(1, data["count"] + 1)),
                    "move_name": [t["name"] for t in data["results"]],
                }
            )

        except Exception as e:
            # Log unexpected parsing/format issues and wrap in ExtractError
            self.logger.exception(f"Extract error: {e}")
            raise ExtractError("Failed to extract Pokémon moves") from e

    def extract_pokemon_abilities(self) -> pd.DataFrame:
        """
        Extracts all Pokémon abilities from the PokeAPI.

        Returns:
            pd.DataFrame: A DataFrame containing Pokémon abilities IDs and names.

        Raises:
            requests.RequestException: If the API request fails.
        """
        try:
            # Endpoint for retrieving all Pokémon abilities
            url = "https://pokeapi.co/api/v2/ability/?offset=0&limit=10000"

            # Fetch JSON data then convert API response into a structured DataFrame
            data = self.get_request(url)

            return pd.DataFrame(
                {
                    "ability_id": list(range(1, data["count"] + 1)),
                    "ability_name": [t["name"] for t in data["results"]],
                }
            )

        except Exception as e:
            # Log unexpected parsing/format issues and wrap in ExtractError
            self.logger.exception(f"Extract error: {e}")
            raise ExtractError("Failed to extract Pokémon abilities") from e

    def extract_pokemons(self, start_pokemon_id: int, end_pokemon_id: int) -> dict:
        """
        Extracts Pokémon data (specifications, abilities, moves, and types)
        from the PokeAPI for a given range of Pokémon IDs.

        Args:
            start_pokemon_id (int): The starting Pokémon ID (inclusive).
            end_pokemon_id (int): The ending Pokémon ID (inclusive).

        Returns:
            dict: A dictionary containing four pandas DataFrames:
                - "specs_df": Pokémon specifications and stats
                - "abilities_df": Pokémon abilities
                - "moves_df": Pokémon moves
                - "types_df": Pokémon types
        """
        # Lists that collect all extracted rows for each category
        specs_list, abilities_list, moves_list, types_list = [], [], [], []

        # Loop through the requested Pokémon ID range
        for pok_id in range(start_pokemon_id, end_pokemon_id + 1):
            # Build URL for each Pokémon ID
            url = f"https://pokeapi.co/api/v2/pokemon/{pok_id}"

            try:
                # Fetch Pokémon data from the API
                data = self.get_request(url)

            except ExtractError:
                # If the API request fails, log the error and skip this Pokémon
                self.logger.error(f"Skipping Pokémon ID {pok_id} due to API errors.")
                continue

            # Extracting base stats
            stats = {s["stat"]["name"]: s["base_stat"] for s in data["stats"]}

            # Add Pokémon specifications (height, weight, stats, etc.)
            specs_list.append(
                {
                    "pokemon_id": data["id"],
                    "name": data["name"],
                    "base_experience": data["base_experience"],
                    "height": data["height"],
                    "weight": data["weight"],
                    **stats,
                }
            )

            # Add each Pokémon ability
            abilities_list.extend(
                [
                    {
                        "pokemon_id": data["id"],
                        "ability_name": a["ability"]["name"],
                        "slot": a["slot"],
                    }
                    for a in data["abilities"]
                ]
            )

            # Add each Pokémon move
            moves_list.extend(
                [
                    {
                        "pokemon_id": data["id"],
                        "move_name": m["move"]["name"],
                    }
                    for m in data["moves"]
                ]
            )

            # Add each Pokémon type
            types_list.extend(
                [
                    {
                        "pokemon_id": data["id"],
                        "type_name": t["type"]["name"],
                    }
                    for t in data["types"]
                ]
            )

        # Convert collected lists into DataFrames
        specs_df = pd.DataFrame(specs_list)
        abilities_df = pd.DataFrame(abilities_list)
        moves_df = pd.DataFrame(moves_list)
        types_df = pd.DataFrame(types_list)

        # Fix PostgreSQL column names
        specs_df.rename(
            columns={"special-attack": "special_attack", "special-defense": "special_defense"},
            inplace=True,
        )

        # Return structured results
        return {
            "specs_df": specs_df,
            "abilities_df": abilities_df,
            "moves_df": moves_df,
            "types_df": types_df,
        }
