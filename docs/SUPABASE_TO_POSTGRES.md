# Sortie de Supabase vers PostgreSQL

## État vérifié dans le dépôt

- Les tests de module utilisent des comptes et des organisations fictifs (`example.test`, « Fictive »). Les migrations SQL décrivent des structures et des règles, mais ne contiennent pas de jeux de données d’initialisation.
- Le fichier de configuration local référence toujours un projet Supabase. Cela ne permet pas de savoir si sa base hébergée contient des données de démonstration ou des données à conserver.
- Aucun inventaire authentifié de la base hébergée n’a été réalisé. Ne pas conclure que cette base est vide ou fictive à partir des seuls fichiers du dépôt.
- Aucun export, import, effacement ou changement de schéma n’a été exécuté sur le projet hébergé.

## Inventaire anonymisé à vérifier

Un administrateur peut exécuter la requête en lecture seule dans l’éditeur SQL du projet Supabase et communiquer uniquement les nombres. Ne pas copier les e-mails, noms, contenus de factures, jetons, mots de passe ou URLs signées.

```sql
SELECT 'auth.users' AS source, count(*) AS rows FROM auth.users
UNION ALL SELECT 'public.profiles', count(*) FROM public.profiles
UNION ALL SELECT 'public.organizations', count(*) FROM public.organizations
UNION ALL SELECT 'public.organization_members', count(*) FROM public.organization_members
UNION ALL SELECT 'public.accounting_firm_clients', count(*) FROM public.accounting_firm_clients
UNION ALL SELECT 'public.organization_invitations', count(*) FROM public.organization_invitations
UNION ALL SELECT 'public.invoices', count(*) FROM public.invoices
UNION ALL SELECT 'public.invoice_lines', count(*) FROM public.invoice_lines
UNION ALL SELECT 'public.invoice_payments', count(*) FROM public.invoice_payments
UNION ALL SELECT 'public.invoice_events', count(*) FROM public.invoice_events
UNION ALL SELECT 'storage.objects (finance-documents)',
  count(*) FROM storage.objects WHERE bucket_id = 'finance-documents';
```

Les nombres n’identifient pas à eux seuls les comptes réels. L’équipe doit examiner les données dans l’interface administrative autorisée et indiquer, sans données personnelles, quelles catégories sont fictives et lesquelles sont à conserver.

## Plan de migration — à valider avant exécution

1. Recevoir et valider l’inventaire anonymisé et le périmètre à conserver.
2. Créer une sauvegarde vérifiée de PostgreSQL et du contenu Storage, sans écraser la base cible.
3. Mapper les utilisateurs et organisations en conservant leurs identifiants autant que possible ; préparer une procédure de réinitialisation de mot de passe si les hash d’authentification ne sont pas portables.
4. Migrer organisations, membres, liens cabinet–clients, invitations encore valides, factures, lignes, paiements et événements vers les tables `m1_*` et `m3_*`. Copier les documents en stockage privé et vérifier leurs empreintes.
5. Comparer les comptages, clés uniques, relations, soldes et empreintes ; tester l’isolation avec deux utilisateurs et deux organisations.
6. Faire valider les résultats par l’équipe avant de planifier le basculement. Conserver la sauvegarde source jusqu’à acceptation explicite.

Aucune étape de ce plan n’est automatisée par le code actuel.
