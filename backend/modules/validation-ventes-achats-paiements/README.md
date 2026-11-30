# Module 3 — validation, ventes, achats et paiements

FastAPI fournit les opérations de lecture et de mise à jour des factures, l’historique d’audit et l’enregistrement des paiements. Les sessions et appartenances à une organisation sont vérifiées dans les tables `m1_*` du même PostgreSQL. Un client ne peut pas consulter les factures d’une autre organisation.

Configurer le même `DATABASE_URL` que les modules 1 et 2, appliquer la migration locale, puis lancer depuis ce dossier :

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Le frontend utilise ces routes plutôt que les fonctions Supabase. Le schéma Drizzle historique est conservé comme référence de migration ; aucune donnée hébergée n’est supprimée ou importée automatiquement. Les statuts `paid` et `partially_paid` ne peuvent être affectés directement : ils sont calculés par l’API de paiement.
