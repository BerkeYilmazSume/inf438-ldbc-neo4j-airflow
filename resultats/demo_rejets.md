# Démonstration de l'étape validate (lignes volontairement erronées)

Jeu de test LDBC (`data_test/ldbc_test`) copié dans un dossier temporaire, plus une ligne fautive par règle. Fichiers de rejets produits : `resultats/demo_rejets/`.

| Fichier | Erreur introduite | Motif attendu | Motif obtenu | OK |
|---|---|---|---|---|
| person | personne sans identifiant | `valeur_nulle_id` | `valeur_nulle_id` | oui |
| person | identifiant de personne déjà présent | `id_en_double` | `id_en_double` | oui |
| person | date de naissance illisible | `date_naissance_invalide` | `date_naissance_invalide` | oui |
| person | naissance (2025) après l'inscription (2010) | `naissance_apres_inscription` | `naissance_apres_inscription` | oui |
| person | ligne tronquée (4 colonnes au lieu de 10) | `nombre_de_colonnes_4` | `nombre_de_colonnes_4` | oui |
| person_isLocatedIn_place | personne située dans un pays au lieu d'une ville | `lieu_pas_une_ville` | `lieu_pas_une_ville` | oui |
| person_knows_person | amitié vers une personne inexistante (référence orpheline) | `personne_inconnue` | `personne_inconnue` | oui |
| person_knows_person | amitié d'une personne avec elle-même | `boucle_sur_soi` | `boucle_sur_soi` | oui |
| person_knows_person | même amitié dans l'autre sens (A-B puis B-A) | `amitie_en_double` | `amitie_en_double` | oui |
| person_knows_person | amitié sans date | `valeur_nulle` | `valeur_nulle` | oui |
| post | message sans date de création | `date_invalide` | `date_invalide` | oui |
| post_hasCreator_person | créateur d'un message inexistant | `message_inconnu` | `message_inconnu` | oui |
| post_isLocatedIn_place | message situé dans un lieu inexistant | `lieu_inconnu` | `lieu_inconnu` | oui |

Total rejeté par validate : 13 ligne(s) (13 erreurs introduites, 0 rejet(s) inattendu(s)).

Rejets par fichier : person = 5, person_isLocatedIn_place = 1, person_knows_person = 4, post = 1, post_hasCreator_person = 1, post_isLocatedIn_place = 1

Résultat : toutes les erreurs sont détectées avec le bon motif, et rien d'autre.
