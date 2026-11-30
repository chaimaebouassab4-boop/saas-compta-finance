# 🧾 SaaS de gestion comptable

Socle de travail pour un SaaS destiné aux cabinets comptables 🏢 et aux PME 💼. La V1 vise le dépôt et le traitement assisté des factures 📄, leur validation humaine ✅, puis le suivi des ventes, des achats et des paiements 💶.

## 🎯 Périmètre V1

- 🔐 Gestion des accès, des cabinets, des entreprises clientes et de la supervision.
- 📤 Dépôt PDF et suivi des factures raccordés ; l’OCR et l’extraction assistée restent à implémenter.
- ✅ Validation humaine, ventes, achats, paiements et indicateurs 📊.
- 🧱 Isolation tenant-scoped implémentée dans les API actuelles ; validation PostgreSQL multi-service encore à réaliser.

⚠️ L'OCR, l'IA 🤖, l'antivirus 🦠, le chiffrement 🔒, l'authentification multifacteur, les contrôles de sécurité 🛡️ et les intégrations 🔌 ne sont pas annoncés comme fonctionnels : ils restent à concevoir et à implémenter. Odoo pourra être étudié ultérieurement 🔭 et ne fait pas partie du socle initial.

## 🔄 Parcours d'une facture

1. 📥 Un membre de l'entreprise dépose une facture.
2. 🗂️ Le module de traitement enregistre le document et suit son état. L'extraction et les contrôles assistés seront ajoutés lorsqu'ils seront définis et développés.
3. 🧑‍💼 Le comptable examine les données et alertes proposées 🚨, puis corrige ✏️, valide ✅ ou rejette ❌ la facture.
4. 📈 Les données validées alimentent le suivi des achats, ventes et paiements ainsi que les indicateurs autorisés.

🤝 Les contrats décrivent l’implémentation actuelle dans [docs/contracts](docs/contracts/README.md). Les tests utilisent des comptes fictifs ; le parcours navigateur complet et l’intégration PostgreSQL restent à valider.

## 🗺️ Structure du dépôt

- 🖥️ `frontend/modules/` : interface regroupée par les trois modules.
- ⚙️ `backend/modules/` : API et logique métier, regroupées par module.
- 🧱 `backend/modules/` : contrôle d’appartenance et isolation tenant-scoped par API.
- 🛠️ `worker/modules/traitement-factures/` : emplacement réservé aux traitements différés du module factures, si retenus.
- 📜 `docs/contracts/` : contrats de données, API, statuts et permissions actuellement implémentés.
- 🐳 `infra/` : configuration locale et Docker, portée par le membre 2.
- 🔍 `tests/security/cross-tenant/` : tests croisés d'isolation et de sécurité entre entreprises.
- 📚 `docs/` : répartition et décisions d'architecture.

💡 Le socle applicatif actuel utilise React/TanStack, FastAPI et PostgreSQL. Les opérations du frontend passent par les API backend et une base PostgreSQL commune.

## 🚀 Démarrage du projet

Créer une base PostgreSQL locale, puis définir le même `DATABASE_URL` dans les fichiers `.env` de chaque module backend, à partir de leurs `.env.example`. Pour le module 2, configurer aussi `STORAGE_PATH` vers un dossier local privé.

Appliquer les migrations dans l’ordre, depuis le dossier de chaque module :

1. `backend/modules/acces-entreprises-supervision` : `python -m alembic upgrade head`
2. `backend/modules/traitement-factures` : `python -m alembic upgrade head`
3. `backend/modules/validation-ventes-achats-paiements` : `python -m alembic upgrade head`

Démarrer ensuite les API dans des terminaux séparés depuis le dossier correspondant :

- Module 1 : `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
- Module 2 : `python -m uvicorn app.main:app --host 127.0.0.1 --port 8001`
- Module 3 : `python -m uvicorn app.main:app --host 127.0.0.1 --port 8002`

Enfin, depuis `frontend/modules/acces-entreprises-supervision`, lancer `npm run dev`. Vite transmet les appels API aux trois services FastAPI. Les tests de chaque backend se lancent avec `python -m pytest -q` depuis son dossier ; les tests frontend avec `npm test`.

⚠️ La migration des données existantes du projet Supabase est suspendue jusqu’à validation de l’inventaire anonymisé et du plan décrits dans [docs/SUPABASE_TO_POSTGRES.md](docs/SUPABASE_TO_POSTGRES.md). 🚫 Ne jamais utiliser de vraies factures ni données clients comme fixtures.

---

## 👥 Répartition de l'équipe

Chaque membre développe le frontend, le backend, les données, les tests et les protections de son propre module. Les sujets transversaux ci-dessous sont partagés comme indiqué dans le plan de répartition.

### 🧩 Membres et modules

#### 1️⃣ Membre 1 — Chaimae Bouassab

**🔐 Accès, entreprises et supervision**

- 🖥️ Frontend : connexion, gestion des utilisateurs et espace du responsable de cabinet (entreprises clientes, état des dossiers, affectations de comptables).
- ⚙️ Backend : API des utilisateurs, entreprises, rôles et affectations comptable–entreprise.
- 🗄️ Données : cabinets, entreprises, utilisateurs, rôles et affectations.
- 🛡️ Sécurité : authentification par sessions opaques, hash de mots de passe et contrôle des rôles côté API ; revue et tests PostgreSQL encore requis.
- 📊 Données et indicateurs : score de risque ou de retard et statistiques d'avancement, à concevoir ; aucune IA n'est encore implémentée.
- 🔁 Responsabilités transversales : règle générale d'isolation entre entreprises et base de l'interface commune (menu, thème 🎨, composants).

#### 2️⃣ Membre 2 — Fatima Zohra Garoud

**📄 Dépôt et traitement des factures**

- 🖥️ Frontend : dépôt, liste des documents avec statuts et écran de révision (document, formulaire, alertes).
- ⚙️ Backend : API de dépôt et suivi du traitement ; traitements en arrière-plan si retenus.
- 🗄️ Données : documents, factures extraites, alertes et doublons.
- 🛡️ Sécurité : vérification des fichiers, empreinte, stockage et accès temporaire, à concevoir et implémenter.
- 🔎 Extraction et données : OCR, extraction de champs, confiance, doublons et mesure de précision, à concevoir et implémenter.
- 🔁 Responsabilités transversales : configuration locale et Docker 🐳.

#### 3️⃣ Membre 3 — Chaimae Abbabri

**✅ Validation, ventes, achats, paiements et indicateurs**

- 🖥️ Frontend : espace comptable, validation, tableau de bord du dirigeant et suivi des paiements 💶.
- ⚙️ Backend : correction, validation, rejet, workflow des statuts et calcul des indicateurs.
- 🗄️ Données : factures, lignes de facture, tiers, paiements et données d'indicateurs.
- 🛡️ Sécurité : journal d'audit 📋, intégrité des validations et droits sur les indicateurs, à concevoir et implémenter.
- 📊 Données et indicateurs : rapprochement paiement–facture, catégorisation et détection d'anomalies, à concevoir et implémenter.
- 🔁 Responsabilités transversales : tests automatiques et intégration continue (CI) 🤖.

#### 🙋‍♀️ Nada

Membre de l'équipe ; **responsabilité à définir avec l'équipe** 🤝. Aucun module ne lui est attribué dans le plan.

### 🔁 Responsabilités transversales

| 📌 Sujet | 👤 Responsable ou règle |
| --- | --- |
| 🧱 Isolation entre entreprises | Chaimae Bouassab définit la règle générale ; chaque membre l'applique à ses propres tables et module. |
| 🎨 Interface commune | Chaimae Bouassab met en place la base ; les autres membres réutilisent les composants communs. |
| 🐳 Configuration locale et Docker | Fatima Zohra Garoud. |
| 🧪 Tests automatiques et CI | Chaimae Abbabri. |
| 🔍 Tests de sécurité croisés | Membre 1 teste le module du membre 2 ; membre 2 celui du membre 3 ; membre 3 celui du membre 1. |
| 📜 Contrats communs | Toute l'équipe les décide en semaine 1 : données, endpoints, formats échangés et permissions. |
| 🔗 Intégration | Intégration hebdomadaire ; les mocks 🎭 permettent d'avancer avant la disponibilité des autres modules. |

## 🗓️ Les étapes du projet

- 📅 Semaine 1 : décisions communes sur données, API, maquettes, Git et Docker.
- 🛠️ Semaines 2–3 : données, backend et sécurité de chaque module.
- 🎨 Semaines 4–5 : frontend et travaux IA/données de chaque module.
- 🏁 Semaine 6 : intégration, tests de sécurité croisés, états de chargement/erreur/vide et corrections.
- 🔮 Phase ultérieure : les extensions citées dans le plan (notes de frais 🧾 et congés 🏖️) sont hors périmètre initial.
### 🤝 Comment avancer ensemble

1. **Définir les contrats en semaine 1** : convenir des modèles de données, des API, des statuts et des permissions dans [`docs/contracts/`](docs/contracts/README.md).
2. **Développer chaque module** : chaque membre prend en charge son interface, son backend, ses données, ses tests et ses protections. Les modules 2 et 3 peuvent utiliser un utilisateur fictif ; le module 3 peut utiliser des factures fictives déjà extraites.
3. **Intégrer chaque semaine** : remplacer progressivement les mocks par les modules disponibles et vérifier leurs échanges.
4. **Ouvrir une pull request** : présenter les changements et demander une revue à une autre membre. Coordonner toute modification de contrat avec les membres concernées ; voir [CONTRIBUTING.md](CONTRIBUTING.md).
5. **Réaliser les tests croisés** : membre 1 teste le module 2, membre 2 teste le module 3 et membre 3 teste le module 1, notamment pour l’isolation entre entreprises.
6. **Finaliser ensemble** : intégrer les modules, traiter les erreurs et états vides, corriger les problèmes et préparer la suite.

📚 Le détail des responsabilités reste disponible dans [docs/REPARTITION.md](docs/REPARTITION.md) et les échanges entre modules dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).