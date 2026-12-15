# Vérification PostgreSQL entre modules

`check_pg_modules.py` crée un serveur PostgreSQL **temporaire** sur un port libre, applique les migrations M1, M2 et M3, vérifie leurs tables et leurs historiques Alembic, puis lance `upload_probe.py`. Il n'utilise aucune base existante. Il nécessite PostgreSQL 19 installé localement sous `C:\Program Files\PostgreSQL\19\bin` (ou la variable `PG_BIN`).

```powershell
python tests/integration/check_pg_modules.py
```

`upload_probe.py` peut aussi vérifier une **base de développement** déjà migrée. Il exige `DATABASE_URL` et `STORAGE_PATH` dans l'environnement. Il crée deux comptes fictifs et deux organisations, teste un dépôt autorisé et trois accès refusés, vérifie la ligne `m2_documents`, puis supprime uniquement les données et le PDF qu'il a créés. Ne l'exécutez pas sur une base de production.

Depuis la racine du dépôt, avec la configuration locale ignorée par Git :

```powershell
$env:STORAGE_PATH = Join-Path $env:TEMP 'mizane_live_upload_probe'
python -m dotenv -f 'backend/modules/acces-entreprises-supervision/.env' run -- python tests/integration/upload_probe.py
```

Le module 2 lit `DATABASE_URL` depuis l'environnement du processus : son fichier `.env` doit être chargé par le lanceur (`python -m dotenv run`, par exemple). Les trois modules doivent recevoir la même URL PostgreSQL. Aucun mot de passe ne doit être ajouté au dépôt.

## Supervision du module 1

`module1_supervision_probe.py` rejoue, sur la même base jetable, deux comptes fictifs, un cabinet et une entreprise, une invitation, des factures insérées uniquement pour les compteurs, puis `GET /supervision` et `GET /members`. Il refuse une URL dont le nom de base contient `prod`. Il efface ensuite les lignes qu’il a créées. Le mode démo du navigateur, décrit dans [docs/DEMO.md](../../docs/DEMO.md), n’utilise pas cette base.
