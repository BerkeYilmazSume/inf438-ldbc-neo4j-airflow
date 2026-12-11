-- Modèle relationnel de l'étape G : quatre tables, clés primaires et étrangères.
-- Exécuté par la tâche load_relationnel dans un schéma propre à chaque facteur d'échelle
-- (sf0_1, sf1, ...) ; search_path est positionné avant l'exécution.
CREATE TABLE country (
    id      BIGINT PRIMARY KEY,
    name    TEXT NOT NULL
);

CREATE TABLE person (
    id                  BIGINT PRIMARY KEY,
    first_name          TEXT NOT NULL,
    last_name           TEXT NOT NULL,
    gender              TEXT,
    birthday            DATE NOT NULL,
    creation_date       TIMESTAMPTZ NOT NULL,
    location_ip         TEXT,
    browser_used        TEXT,
    languages           TEXT,
    emails              TEXT,
    age                 INTEGER,
    tranche_age         TEXT,
    tranche_age_adaptee TEXT,
    city_id             BIGINT          -- pas de table City dans le modèle à 4 tables du sujet
);

-- Une ligne par amitié (person1_id < person2_id), comme KNOWS dans Neo4j.
CREATE TABLE knows (
    person1_id      BIGINT NOT NULL REFERENCES person(id),
    person2_id      BIGINT NOT NULL REFERENCES person(id),
    creation_date   TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (person1_id, person2_id),
    CHECK (person1_id < person2_id)
);

CREATE TABLE visited (
    person_id       BIGINT NOT NULL REFERENCES person(id),
    country_id      BIGINT NOT NULL REFERENCES country(id),
    nb_messages     INTEGER NOT NULL CHECK (nb_messages >= 1),
    PRIMARY KEY (person_id, country_id)
);

-- Vue symétrique : chaque amitié dans les deux sens (équivalent de -[:KNOWS]- sans direction).
CREATE VIEW amis AS
    SELECT person1_id AS id, person2_id AS ami FROM knows
    UNION ALL
    SELECT person2_id AS id, person1_id AS ami FROM knows;
