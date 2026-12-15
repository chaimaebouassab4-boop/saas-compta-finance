# Mode démonstration

La route `/demo` sert à présenter Mizane sans compte et sans base. Elle est réservée au module d’accès et de supervision.

## Ce que contient le jeu fictif

- Deux organisations : **Atelier Lumière · DÉMO** (entreprise) et **Cabinet Horizon · DÉMO** (cabinet).
- Deux comptes utilisables dans l’écran : **Nadia El Fassi** (`nadia.elfassi@demo.invalid`, responsable) et **Karim Bennani** (`karim.bennani@demo.invalid`, comptable de l’atelier seulement).
- Un membre non connectable, **Omar Tazi**, comptable du cabinet.
- Des factures fictives aux statuts importé, à vérifier, à corriger, brouillon, validé, émise, partiellement payée et payée.
- Un PDF généré dans le navigateur pour `facture-fictive-horizon.pdf`, visible en ouvrant la facture `FA-DEMO-PDF` du cabinet.

Les adresses utilisent le domaine réservé `.invalid`. Aucun mot de passe n’est enregistré.

## Isolation

Le mode démo ne lit ni n’écrit les API des modules 1, 2 et 3. Il n’utilise pas le jeton de session d’un vrai compte, même si ce jeton est encore présent dans le navigateur. Les factures affichées vivent dans la mémoire de la page. Karim ne voit pas le cabinet : son jeu ne contient que l’atelier.

Un vrai compte, sur `/espace`, n’affiche les dossiers à traiter et les corrections attendues que lorsque `GET /supervision` a répondu. Si cette API échoue, l’écran montre une erreur et un bouton pour réessayer, pas un zéro de remplacement.

## Réinitialiser la démo

1. Ouvrir `/demo`.
2. Cliquer sur **Réinitialiser la démonstration**, ou recharger la page.
3. Le jeu d’origine revient : Nadia, l’atelier sélectionné, les factures fictives initiales. Les modifications faites dans la session (validation, paiement, import) disparaissent.

Cela ne touche aucune ligne PostgreSQL. Il n’y a pas de script de nettoyage de base pour ce mode, parce qu’il n’écrit rien.

Changer de compte fictif recharge aussi le jeu de ce compte. Le bouton de réinitialisation revient en plus sur Nadia.
