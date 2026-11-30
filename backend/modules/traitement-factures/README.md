# Module 2 — dépôt et stockage des documents

`POST /invoices/upload` accepte un fichier PDF et l’UUID d’organisation en formulaire multipart (`file`, `organization_id`). Envoyer le jeton Bearer délivré par l’API du module 1.

Le service vérifie le hash du jeton et l’appartenance de son utilisateur à l’organisation dans la même base PostgreSQL, avant d’enregistrer le document. Le fichier est conservé dans le dossier privé `STORAGE_PATH`; son empreinte SHA-256 et ses métadonnées sont enregistrées dans `m2_documents`.

Configurer `DATABASE_URL` (identique aux autres modules) et éventuellement `STORAGE_PATH`. Appliquer les migrations du module 1 puis celles du module 2 avant de lancer l’API :

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Le dépôt utilise actuellement la validation PDF du module 2. L’OCR et la détection des doublons ne sont pas encore implémentés.
