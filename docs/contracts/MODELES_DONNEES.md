# Modèles de données — structure locale actuelle

Les trois services utilisent le même PostgreSQL et gardent leurs tables préfixées par module. Les identifiants sont des UUID au format texte ; les tables de versions Alembic sont séparées.

| Module | Données principales |
| --- | --- |
| 1 — accès | `m1_users`, `m1_sessions` (hash uniquement), `m1_organizations`, `m1_memberships`, `m1_invitations` |
| 2 — documents | `m2_documents`, `m2_extracted_invoices`, avec métadonnées et chemin de stockage privé |
| 3 — finance | `m3_invoices`, `m3_invoice_events`, `m3_invoice_payments` |

Une facture du module 3 peut référencer un document du module 2. Les données de facture et les relations inter-modules sont vérifiées par les API ; les tables de facturation ne déclarent pas toutes des clés étrangères vers les organisations du module 1.

Chaque accès doit être filtré par organisation et autorisé via `m1_memberships`. Les tests utilisent des comptes fictifs. L’inventaire et le mapping des anciennes données Supabase sont distincts et ne sont pas encore réalisés ; voir [le plan de transition](../SUPABASE_TO_POSTGRES.md).
