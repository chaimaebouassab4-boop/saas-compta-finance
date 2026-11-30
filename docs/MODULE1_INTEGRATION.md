# Member 1 — état d’intégration PostgreSQL

## Raccordements réalisés

- Module 1 FastAPI : comptes, sessions bcrypt, organisations, memberships, invitations, permissions et supervision sur PostgreSQL.
- Module 2 FastAPI : dépôt PDF et téléchargement privé avec validation du même jeton et de l’appartenance à `m1_memberships`.
- Module 3 FastAPI : factures tenant-scoped, contrôles de validation, audit et paiements.
- React : connexion, session, organisations, factures, historique, pièces jointes et paiements via les trois clients API. Vite proxy les API locales sur 8000, 8001 et 8002.
- Supprimé du chemin actif : transition PostgREST et clients/middlewares Supabase frontend. Les migrations SQL/Drizzle historiques restent disponibles pour le mapping.

## Validation effectuée

- Frontend : 12 tests Vitest réussis, build production réussi, `npx tsc --noEmit` réussi ; ESLint sans erreur (6 avertissements préexistants `react-refresh/only-export-components`).
- Backend : M1 2 tests, M2 3 tests, M3 1 test réussis. Les fixtures utilisent SQLite et deux identités/organisations fictives.
- `alembic upgrade head --sql` génère correctement le SQL des trois migrations avec une URL PostgreSQL fictive.
- `pg_ctl`, `initdb` et `psql` ne sont pas disponibles ici : les migrations n’ont donc pas été appliquées à un serveur PostgreSQL. Aucun parcours navigateur complet à deux utilisateurs/deux organisations n’a été réalisé.

Les tests unitaires et la génération SQL ne remplacent pas cette validation PostgreSQL multi-service.
- Aucun accès à la base hébergée, export/import de données, suppression, commit ou push n’a été effectué.

Le projet n’est donc pas encore validé pour production. L’orchestration Docker, une vérification d’intégration PostgreSQL et les contrôles du parcours navigateur restent à faire.

## Données hébergées

Les nombres de données et leur caractère fictif/réel restent inconnus. La connexion locale à Supabase et son usage applicatif ont été retirés, mais la configuration/migrations historiques peuvent encore être présentes dans le dépôt. Suivre [le plan d’inventaire et de migration](SUPABASE_TO_POSTGRES.md) avant toute bascule de données ; ne pas effacer l’instance source.
