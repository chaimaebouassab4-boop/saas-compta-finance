# Statuts de facture — API actuelle

| Statut | Signification actuelle |
| --- | --- |
| `imported` | Document ou facture importé, en attente de traitement |
| `needs_review` | À vérifier |
| `needs_correction` | Correction demandée |
| `validated` | Validée par le workflow de révision |
| `draft` | Brouillon manuel |
| `issued` | Facture émise ; le serveur contrôle les champs et totaux requis |
| `partially_paid` | Paiement partiel enregistré |
| `paid` | Solde payé |

Une facture peut être créée comme `imported`, `needs_review`, `needs_correction`, `draft` ou `issued`. La validation doit passer par une mise à jour après contrôles de complétude, cohérence des montants et doublons. Les statuts `partially_paid` et `paid` sont gérés par l’API de paiement, pas directement par les routes de création ou de modification.

La liste des valeurs et les contrôles sont implémentés, mais toutes les transitions entre statuts ne sont pas encore limitées à une machine d’état formelle. Les règles définitives de rejet, verrouillage après validation et correction après émission restent à convenir avec l’équipe.
