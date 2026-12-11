-- Pour la mesure « sans index » : on retire les index secondaires (les clés primaires restent,
-- car elles portent les contraintes d'intégrité ; à signaler dans le rapport).
DROP INDEX IF EXISTS knows_person1_idx;
DROP INDEX IF EXISTS knows_person2_idx;
DROP INDEX IF EXISTS visited_country_idx;
