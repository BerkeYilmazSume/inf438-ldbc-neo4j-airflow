-- Index demandés par le sujet : un sur chacune des deux colonnes de la table des amitiés.
CREATE INDEX IF NOT EXISTS knows_person1_idx ON knows (person1_id);
CREATE INDEX IF NOT EXISTS knows_person2_idx ON knows (person2_id);
CREATE INDEX IF NOT EXISTS visited_country_idx ON visited (country_id);
