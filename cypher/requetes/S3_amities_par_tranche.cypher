// Supplémentaire. Répartition des amitiés selon les tranches d'âge (paires de tranches, sans ordre).
// trancheAgeAdaptee = tranches du sujet, ou tranches adaptées si celles du sujet sont vides (voir transform).
MATCH (a:Person)-[:KNOWS]->(b:Person)
WITH CASE WHEN a.trancheAgeAdaptee <= b.trancheAgeAdaptee
          THEN [a.trancheAgeAdaptee, b.trancheAgeAdaptee]
          ELSE [b.trancheAgeAdaptee, a.trancheAgeAdaptee] END AS paire
RETURN paire[0] AS tranche1, paire[1] AS tranche2, count(*) AS nbAmities,
       paire[0] = paire[1] AS memeTranche
ORDER BY tranche1, tranche2
