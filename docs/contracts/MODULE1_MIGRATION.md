# Module 1 — identité et transition de données

## Architecture actuellement raccordée

Le module 1 est l’autorité locale pour les utilisateurs, les sessions, les organisations, leurs membres, les invitations et les permissions. Il utilise PostgreSQL via `DATABASE_URL`. Les modules 2 et 3 valident les mêmes sessions et contrôlent `m1_memberships`.

Les jetons Bearer sont générés aléatoirement ; seuls leurs hash SHA-256 sont conservés dans `m1_sessions`. Les mots de passe sont stockés sous forme de hash bcrypt. Les sessions expirent après huit heures ; les invitations sont à usage unique et expirent après sept jours.

## Endpoints disponibles

| Méthode et chemin | Fonction |
| --- | --- |
| `POST /auth/register`, `POST /auth/login` | Créer un compte ou ouvrir une session |
| `GET /auth/session`, `GET /me`, `PATCH /me`, `POST /auth/logout` | Lire le compte, modifier son profil et révoquer sa session |
| `GET /organizations`, `POST /organizations` | Lister les organisations accessibles ou en créer une |
| `GET /organizations/{id}`, `GET /organizations/{id}/permissions` | Lire une organisation et ses permissions |
| `GET /organizations/{id}/members`, `PATCH /organizations/{id}/members/{user_id}` | Gérer les membres et leurs rôles |
| `POST /organizations/{id}/invitations`, `POST /invitations/accept` | Créer et accepter une invitation |
| `GET /supervision` | Retourner les compteurs des organisations du membre |

Le rôle `company_owner` est attribué au créateur d’une entreprise ; le créateur d’un cabinet reçoit `firm_manager`. Les gestionnaires peuvent inviter et modifier les rôles ; une invitation acceptée ajoute un `accountant`. Les liens cabinet–client ne sont pas encore implémentés.

## Échanges avec les autres modules

- Module 2 : `POST /invoices/upload` reçoit `organization_id` et un PDF en multipart ; `GET /invoices/documents/{document_id}/file` vérifie le jeton et l’appartenance avant de renvoyer le fichier.
- Module 3 : les routes `/invoices`, `/invoices/{id}`, `/invoices/{id}/events` et `/invoices/{id}/payments` vérifient la session partagée et l’organisation.
- Les trois modules utilisent une base commune et des tables Alembic indépendantes (`m1_alembic_version`, `m2_alembic_version`, `m3_alembic_version`). Appliquer les migrations dans l’ordre 1 → 2 → 3.

## Limites de validation

Les tests backend utilisent SQLite et des identités fictives. Les tests frontend utilisent des mocks. Les migrations n’ont pas encore été exécutées sur un serveur PostgreSQL pour cette architecture, et aucun parcours navigateur réel à deux utilisateurs/deux organisations n’a été réalisé. Ne pas traiter ces résultats comme une validation de production.

## Données Supabase existantes

Les anciennes migrations SQL/Drizzle restent une référence pour le mapping. Le contenu de la base hébergée n’a pas été inspecté ; aucun compte ni fichier n’a été exporté, importé ou supprimé. Avant une migration de données, obtenir l’inventaire anonymisé et faire valider le plan non destructif dans [docs/SUPABASE_TO_POSTGRES.md](../SUPABASE_TO_POSTGRES.md). Les mots de passe existants pourraient nécessiter une réinitialisation ; aucun mécanisme de migration automatique n’est fourni.

## Contrat proposé, non implémenté

Le tableau de bord du responsable n’affiche que les organisations dont l’utilisateur est membre. Il n’existe pas encore d’affectation cabinet → entreprise cliente distincte de `m1_memberships`. Le mode démo simule cette vue avec deux appartenances fictives en mémoire ; il ne crée aucun lien en base.

Proposition à trancher avec l’équipe avant implémentation :

| Méthode et chemin | Rôle | Effet |
| --- | --- | --- |
| `GET /organizations/{cabinet_id}/assignments` | `firm_manager` du cabinet | Lister les entreprises clientes liées et le comptable affecté |
| `POST /organizations/{cabinet_id}/assignments` | `firm_manager` du cabinet | Lier `{ client_organization_id, accountant_user_id }` sans donner au cabinet un accès hors de cette liaison |
| `DELETE /organizations/{cabinet_id}/assignments/{client_organization_id}` | `firm_manager` du cabinet | Retirer la liaison |

Tant que ce contrat n’est pas accepté, `GET /supervision` reste limité aux organisations du membre. Les montants de ventes, d’achats et d’encaissements sont encore additionnés dans le navigateur à partir de `GET /invoices` (module 3). Un futur `GET /organizations/{id}/invoice-metrics`, côté module 3, éviterait ce calcul local. Il n’est pas ajouté ici.
