# Permissions — règles actuellement implémentées

| Action | `company_owner` | `firm_manager` | `accountant` |
| --- | --- | --- | --- |
| Accéder aux données de son organisation | Oui | Oui | Oui |
| Gérer les membres et créer des invitations | Oui | Oui | Non |
| Modifier les rôles | Oui | Oui | Non |
| Traiter/valider des factures et enregistrer un paiement | Oui | Oui | Oui |

Chaque API vérifie côté serveur le jeton et l’appartenance à l’organisation. Le module 2 limite aussi le téléchargement du document à cette organisation. Le module 3 limite factures, événements et paiements au tenant de la facture.

Le rôle `company_owner` est attribué au créateur d’une entreprise et ne peut pas être transféré par la route de modification des rôles. Le rôle `firm_manager` ne peut pas être affecté à une entreprise. Les invitations sont à usage unique, expirent après sept jours et ajoutent le membre comme `accountant`.

Cette matrice décrit le comportement courant du code, pas un modèle de conformité final. Les affectations cabinet–client, les permissions de lecture seule, la séparation entre vente et achat et les contrôles d’administration plus fins ne sont pas encore implémentés. Les suites actuelles testent des données fictives ; l’isolation reste à vérifier sur PostgreSQL réel.
