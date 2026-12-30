# Lecture unique de la règle d'arrêt de la recette A

Lecture scellée du 30/12/2026 à 11h07 UTC, sur GO écrit de Steph. C'est le
31e jour, premier jour permis par la règle gelée le 25/11
(`docs/REGLE_ARRET.md`, PR #44). Le dépôt est public : ce document ne donne
que des agrégats et la décision, sans aucune probabilité ni aucun gain course
par course.

## Décision

**Décision de la règle gelée : `MAINTIEN_RECETTE_A`.**

La règle ordonnait le retour au moteur actuel si tout l'intervalle de
confiance du gain passait sous zéro. Ce n'est pas le cas : il est tout entier
**au-dessus** de zéro. La recette A reste en production sur l'édition du
matin. T-90, T-30 et T-15 gardent NVE, comme avant.

## Résultat

Gain : log-vraisemblance du gagnant, recette A publiée moins témoin NVE
archivé dans la même édition, au matin (`T_MATIN`).

| Mesure | Valeur |
|---|---|
| Éditions lues | 750, sur 112 réunions, du 30/11 au 29/12 (30 jours) |
| Gain moyen par édition | **+0,00873** |
| IC95, bootstrap par réunion (4 000 tirages, graine 20260928) | **[+0,00196 ; +0,01534]** |
| Borne haute < 0 (retour) ? | Non |
| Réunions lues (minimum : 20) | 112 |

En moyenne géométrique, la recette A donne au gagnant une probabilité environ
0,9 % plus élevée que le moteur actuel (e^0,00873 ≈ 1,0088).

## Éditions lues

| Étape | Éditions |
|---|---|
| Éditions du matin de la fenêtre | 930 |
| Sans marché réel au verrou (repli `MARCHE_ABSENT`), hors éligibilité | −180 |
| **Éditions éligibles avec arrivée définitive** | **750** |
| Exclusions (arrivée, dead-heat, témoin, clé, marqueur, gagnant) | 0 |
| **Éditions lues, en recette A avec un témoin complet** | **750 (100 %)** |

Clé gelée, identique sur toute la fenêtre : `A_lineaire_0.90_0.10`,
`nve-2026-11-30`, `fond-matin-e570d663793c`. Témoin : `nve-2026-10-07`.

## Rappel de la lecture du 12/11

| | Ombre (12/11) | Production (30/12) |
|---|---|---|
| Période | 08/10 au 11/11 | 30/11 au 29/12 |
| Éditions, réunions | 800, 149 | 750, 112 |
| Gain moyen | +0,00706 | +0,00873 |
| IC95 | [+0,00126 ; +0,01326] | [+0,00196 ; +0,01534] |

Les deux périodes n'ont aucune course en commun. Chaque lecture garde sa
propre règle : elles ne sont pas fusionnées en un seul calcul.

## Ce que cette lecture ne dit pas

- Elle compare la qualité des probabilités de deux moteurs. Elle ne mesure
  pas un rendement de paris.
- Elle ne porte que sur l'édition du matin à marché réel.
- Aucun résultat par période, par discipline ou par hippodrome n'est publié :
  ce serait une analyse hors de la règle.

## Traçabilité

- **Exécution.** Workflow « Lecture unique de la règle d'arrêt », run
  `52737137998`, lancé à la main (`workflow_dispatch`) sur `main`. La ligne
  `REGLE_ARRET_LECTURE` est produite à 11h07m44s UTC.
- **Commit lu.** `f44038dcee4b06d8e0bd8d3027b205c6d860e48e`, la fusion de la
  PR #49.
- **Lecteur inchangé depuis le gel.** Les sha256 ont été vérifiés dans le run :
  - `turf_lab/regle_arret.py` : `a2bacbea6bca7d96caec129493651d65a81d4868f3c0b544689826f4d0c5623d`
  - `turf_lab/ombre_lecture.py` : `5c3b379b903378ac471c5e66562a51eeac23697d64b8ac94fe9f49dfee58fa61`
  - `turf_lab/ombre.py` : `79fee2b28ba07e1577a705086ae3866b3158cee0bf5813b3ad06dc74785fb5b7`
  - `turf_lab/r2_store.py` : `4f3d5c4471dca1a15119bd15e65479d8cacb64b9eda272206d59c5edeaeb9a80`
- **Exécution unique.** Le run a vérifié qu'aucune exécution réussie
  n'existait et que ce document n'existait pas. Ce document étant publié, tout
  nouveau lancement est refusé.
- **Base lue.** Une copie en lecture seule, jamais renvoyée sur R2, de sha256
  `51ddc9f6616711cfc23a9ce5c3d6c786534461b472f24cb88d26c7a80e23502a`.
- **Empreinte des courses lues et de leurs gains.**
  `aaefa772ea6d4e903e4c3eb16f6bde7875142071f56a329931bd636f8a6798a0`.
