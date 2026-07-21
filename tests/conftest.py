from unittest.mock import MagicMock

import pandas as pd
import pytest


@pytest.fixture
def extracted_data():
    ref = {
        "types": pd.DataFrame({"type_id": [7], "type_name": ["water"]}),
        "moves": pd.DataFrame({"move_id": [8], "move_name": ["water-gun"]}),
        "abilities": pd.DataFrame({"ability_id": [9], "ability_name": ["torrent"]}),
    }
    poke = {
        "specs_df": pd.DataFrame(
            {"pokemon_id": [7], "name": ["squirtle"], "height": [5], "weight": [90]}
        ),
        "types_df": pd.DataFrame({"pokemon_id": [7], "type_name": ["water"]}),
        "moves_df": pd.DataFrame({"pokemon_id": [7], "move_name": ["water-gun"]}),
        "abilities_df": pd.DataFrame(
            {"pokemon_id": [7], "ability_name": ["torrent"], "slot": [1]}
        ),
    }

    return ref, poke


@pytest.fixture
def load_all_inputs():
    engine = MagicMock()
    conn = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn

    ref = {
        "types": pd.DataFrame({"type_id": [2], "type_name": ["fire"]}),
        "moves": pd.DataFrame({"move_id": [2], "move_name": ["scratch"]}),
        "abilities": pd.DataFrame({"ability_id": [2], "ability_name": ["blaze"]}),
    }
    poke = {"specs_df": pd.DataFrame({"pokemon_id": [4], "name": ["charmander"]})}
    transformed = {
        "ptypes": pd.DataFrame({"pokemon_id": [4], "type_id": [2]}),
        "pmoves": pd.DataFrame({"pokemon_id": [4], "move_id": [2]}),
        "pabilities": pd.DataFrame({"pokemon_id": [4], "ability_id": [2], "slot": [1]}),
    }

    return transformed, ref, poke, engine
