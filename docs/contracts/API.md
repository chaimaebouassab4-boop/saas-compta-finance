# API — endpoints locaux actuels

Les services exposent une API JSON FastAPI, sauf le dépôt/téléchargement de documents du module 2. En développement, Vite transmet les chemins `/api/module1`, `/api/module2` et `/api/module3` vers les ports 8000, 8001 et 8002. Les endpoints protégés utilisent le même en-tête `Authorization: Bearer <token>`.

## Module 1 — identité et organisations

Les endpoints d’inscription/connexion, profil, organisations, membres, permissions, invitations et supervision sont détaillés dans [le contrat de migration du module 1](MODULE1_MIGRATION.md).

## Module 2 — documents

| Méthode et chemin | Entrée | Résultat |
| --- | --- | --- |
| `POST /invoices/upload` | Multipart `organization_id`, `file` (PDF) | Identifiant du document et état de dépôt |
| `GET /invoices/documents/{document_id}/file` | Session Bearer | Fichier, si l’utilisateur est membre de son organisation |

Les documents restent en stockage privé local ; l’application ne publie pas d’URL publique.

## Module 3 — factures et paiements

| Méthode et chemin | Fonction |
| --- | --- |
| `GET /invoices?organization_id=...` | Lister les factures du tenant |
| `POST /invoices` | Créer une facture |
| `PATCH /invoices/{invoice_id}` | Modifier la facture et enregistrer l’événement d’audit |
| `GET /invoices/{invoice_id}/events` | Lire l’historique d’audit |
| `POST /invoices/{invoice_id}/payments` | Enregistrer un paiement sur une facture de vente émise |

Les formes exactes des entrées/réponses se trouvent dans les schémas Pydantic du module. Les erreurs utilisent les statuts HTTP 401/403/404/409/422 selon le cas.

## Limites

L’orchestration de production, la pagination, les limites de débit et l’intégration réelle PostgreSQL ne sont pas encore validées. Les exemples et tests doivent utiliser des données fictives.
