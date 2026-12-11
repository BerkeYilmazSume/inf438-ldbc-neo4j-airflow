-- R3. Plus court chemin entre X et Y, 4 étapes au maximum, avec une CTE récursive.
-- UNION (et non UNION ALL) supprime les couples (personne, profondeur) déjà vus : chaque niveau
-- contient au plus une ligne par personne, ce qui évite l'explosion du nombre de chemins.
-- Paramètres : %(personX)s, %(personY)s
WITH RECURSIVE parcours(id, profondeur) AS (
    SELECT %(personX)s::BIGINT, 0
    UNION
    SELECT a.ami, p.profondeur + 1
    FROM parcours p
    JOIN amis a ON a.id = p.id
    WHERE p.profondeur < 4
)
SELECT min(profondeur) IS NOT NULL AS lien, min(profondeur) AS etapes
FROM parcours
WHERE id = %(personY)s
