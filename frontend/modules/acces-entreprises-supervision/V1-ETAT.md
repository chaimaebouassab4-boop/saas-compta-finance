# V1 Mizane — état local

## Démarrage

Créer et migrer la base PostgreSQL, lancer les trois API FastAPI puis le frontend selon les instructions de la racine du dépôt. Le frontend utilise Vite pour proxyfier les API locales.

## Fonctionnalités actuellement raccordées

- Connexion/inscription, profil, organisations, memberships, invitations et permissions via le module 1 PostgreSQL.
- Dépôt et téléchargement privé de PDF via le module 2 ; seules les factures PDF sont acceptées.
- Création, modification, validation, audit et paiement de factures via le module 3.
- Mode démonstration avec des données fictives en mémoire.

L’application n’utilise plus les clients Supabase ou Lovable Auth. Les anciennes migrations SQL/Drizzle restent présentes comme référence pour le futur mapping. L’OCR/IA, la confirmation e-mail, Google OAuth, l’affectation cabinet–client et une machine d’état formelle ne sont pas fournis.

## Vérifications et limites

Les tests frontend (12), le build, le contrôle TypeScript et ESLint (aucune erreur, six avertissements Fast Refresh) passent. Les suites backend passent avec SQLite : module 1 (2), module 2 (3), module 3 (1). Les trois migrations produisent leur SQL hors ligne ; elles n’ont pas été appliquées à un serveur PostgreSQL disponible ici.

Aucun parcours navigateur réel avec une base PostgreSQL et deux organisations n’a été réalisé. Les données existantes du projet hébergé n’ont pas été consultées, exportées, importées ou supprimées. Voir le [plan d’inventaire et de migration](../../../docs/SUPABASE_TO_POSTGRES.md) avant toute bascule de données. Le projet reste à valider avant production.
