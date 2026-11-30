# Contrats communs

Ces documents décrivent le schéma et les comportements locaux actuels. Ils doivent évoluer avec l’implémentation et ne signifient pas que les parcours PostgreSQL multi-service ou de production ont tous été validés.

- [Modèles de données](MODELES_DONNEES.md) : entités, champs, relations, identifiants et règles d’isolation.
- [API](API.md) : endpoints, formats d’échange, erreurs, authentification et conventions de version.
- [Statuts de facture](STATUTS_FACTURE.md) : états, transitions, acteur autorisé et résultat de chaque transition.
- [Permissions](PERMISSIONS.md) : rôles, actions, périmètres d’entreprise et vérifications requises.

Une modification touchant plusieurs modules suit la procédure de changement de contrat décrite dans [CONTRIBUTING.md](../../CONTRIBUTING.md). Les données de la base hébergée Supabase restent hors du périmètre tant que l’inventaire et le plan de [transition de données](../SUPABASE_TO_POSTGRES.md) n’ont pas été revus.
