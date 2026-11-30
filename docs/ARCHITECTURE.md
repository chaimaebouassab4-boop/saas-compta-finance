# Architecture actuelle

Le socle local utilise React/TanStack, trois services FastAPI et une base PostgreSQL partagée. Les applications sont séparées par module ; elles utilisent des tables de version Alembic distinctes dans la même base.

## Modules

- `frontend/modules/acces-entreprises-supervision/` : interface React et clients des trois API.
- `backend/modules/acces-entreprises-supervision/` : utilisateurs, hash des mots de passe, sessions, organisations, appartenances, invitations et compteurs de supervision.
- `backend/modules/traitement-factures/` : validation PDF, stockage privé local, métadonnées et téléchargement protégé.
- `backend/modules/validation-ventes-achats-paiements/` : factures, workflow de validation, journal d’audit et paiements.
- `docs/contracts/` : contrats communs aux modules.
- `infra/` : orchestration de développement/Docker à compléter ; elle n’est pas encore fournie.

## Échanges et isolation

1. Le module 1 crée les comptes et émet des sessions Bearer opaques. Seul le hash SHA-256 du jeton est conservé dans `m1_sessions`.
2. Les modules 2 et 3 valident le même jeton contre `m1_sessions` et vérifient l’appartenance à l’organisation via `m1_memberships`.
3. Le module 2 conserve les documents en stockage privé local et n’autorise le téléchargement qu’aux membres de l’organisation concernée.
4. Le module 3 limite les factures, événements et paiements à l’organisation autorisée.
5. Les API utilisent respectivement les ports 8000, 8001 et 8002 en développement ; Vite transmet les appels depuis l’origine frontend.

Les tests actuels utilisent des données fictives et des bases SQLite de test. Ils vérifient les règles des API mais ne remplacent pas une validation des trois migrations sur un serveur PostgreSQL ni un parcours navigateur avec deux comptes.

## Transition de données

Le schéma Supabase/Drizzle reste une source historique utile pour le mapping. Le contenu de la base hébergée n’a pas été inspecté et aucune donnée n’a été importée ou supprimée. Suivre [le plan de transition Supabase vers PostgreSQL](SUPABASE_TO_POSTGRES.md) avant toute bascule de données.
