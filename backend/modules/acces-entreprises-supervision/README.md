# Module 1 — comptes et organisations PostgreSQL

FastAPI gère l’inscription, la connexion, les sessions, les profils, les organisations, leurs membres, les invitations et les permissions. Les mots de passe sont stockés sous forme de hash bcrypt ; les jetons aléatoires de session sont stockés sous forme de hash et expirent après huit heures.

## Configuration et lancement

Configurer `DATABASE_URL` dans `.env` à partir de `.env.example`. Tous les modules backend doivent utiliser la même base PostgreSQL.

Appliquer d’abord les migrations des modules dans cet ordre : module 1, module 2, module 3. Depuis chaque dossier backend, lancer `alembic upgrade head`. Puis démarrer :

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Le frontend transmet `/api/module1/*` au port 8000. L’API utilise un jeton Bearer partagé par les autres services FastAPI ; chaque service vérifie le hash du jeton et l’appartenance à l’organisation dans PostgreSQL.

## Vérification

`python -m pytest -q` utilise SQLite et des comptes fictifs. Ces tests ne se connectent pas à la base PostgreSQL hébergée. Ne pas importer les données Supabase avant d’avoir examiné l’inventaire anonymisé et validé un plan de migration.
