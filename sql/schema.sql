-- Pokémon Database Schema
-- Created for PokePipeline project
-- Author: Majdy Yousef
-- ==============================

-- Create the schema if it doesn't exist and set it as the default for all upcoming table creations
CREATE SCHEMA IF NOT EXISTS pokemon_schema;
SET search_path TO pokemon_schema;


-- Table: pokemons (Stores general Pokémon information)
CREATE TABLE IF NOT EXISTS pokemons (
    pokemon_id SERIAL PRIMARY KEY,         -- unique Pokémon ID
    name VARCHAR(100) NOT NULL,            -- Pokémon name
    base_experience INT,                   -- experience gained from defeating this Pokémon
    height INT,                            -- height in decimeters
    weight INT,                            -- weight in hectograms
    hp INT,                                -- base HP stat
    attack INT,                            -- base attack stat
    defense INT,                           -- base defense stat
    special_attack INT,                    -- base special attack stat
    special_defense INT,                   -- base special defense stat
    speed INT                              -- base speed stat
);

-- Table: moves (All possible moves in the game)
CREATE TABLE IF NOT EXISTS moves (
    move_id SERIAL PRIMARY KEY,            -- unique move ID
    move_name VARCHAR(100) NOT NULL UNIQUE -- name of the move
);


-- Table: pokemon_moves (Relationship between Pokémon and their moves)
CREATE TABLE IF NOT EXISTS pokemon_moves (
    pokemon_id INT NOT NULL,
    move_id INT NOT NULL,
    PRIMARY KEY (pokemon_id, move_id),     -- composite key (unique pair)
    FOREIGN KEY (pokemon_id) REFERENCES pokemons(pokemon_id) ON DELETE CASCADE,
    FOREIGN KEY (move_id) REFERENCES moves(move_id) ON DELETE CASCADE
);

-- Table: abilities (Pokémon abilities like Overgrow, Blaze, etc.)
CREATE TABLE IF NOT EXISTS abilities (
    ability_id SERIAL PRIMARY KEY,         -- unique ability ID
    ability_name VARCHAR(100) NOT NULL UNIQUE -- name of the ability
);

-- Table: pokemon_abilities (Relationship between Pokémon and their abilities)
CREATE TABLE IF NOT EXISTS pokemon_abilities (
    pokemon_id INT NOT NULL,
    slot INT,                              -- ability slot number (e.g., 1, 2, 3)
    ability_id INT NOT NULL,
    PRIMARY KEY (pokemon_id, ability_id),
    FOREIGN KEY (pokemon_id) REFERENCES pokemons(pokemon_id) ON DELETE CASCADE,
    FOREIGN KEY (ability_id) REFERENCES abilities(ability_id) ON DELETE CASCADE
);

-- Table: types (Pokémon elemental types (Fire, Water, Grass, etc.)
CREATE TABLE IF NOT EXISTS types (
    type_id SERIAL PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL UNIQUE
);

-- Table: pokemon_types (Relationship between Pokémon and their types)
CREATE TABLE IF NOT EXISTS pokemon_types (
    pokemon_id INT NOT NULL,
    type_id INT NOT NULL,
    PRIMARY KEY (pokemon_id, type_id),
    FOREIGN KEY (pokemon_id) REFERENCES pokemons(pokemon_id) ON DELETE CASCADE,
    FOREIGN KEY (type_id) REFERENCES types(type_id) ON DELETE CASCADE
);

