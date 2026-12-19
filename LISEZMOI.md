# Lacrosse en France

Encyclopédie libre et sourcée du lacrosse en France.

- `contenu/donnees/clubs.yaml` : une fiche par club.
- `contenu/donnees/sources.yaml` : une entrée par page consultée.
- `contenu/donnees/associations.csv` : annonces du Journal officiel.
- `contenu/donnees/chronologie.yaml` : dates hors déclarations d'associations.
- `contenu/pages/*.md` : règles, glossaire, à propos.

## Mentions

`[s:ID]` source, `[jo:NUMERO]` Journal officiel, `[c]` à confirmer, `[club]` déclaré par le club,
`[x]` sources contradictoires, `[t:Nom, date]` témoignage.

## Construire

    pip install pyyaml markdown
    python3 construire.py

La construction s'arrête si un fait n'a ni source ni mention. Le site est dans `public/`.

## Publier

Sur GitHub : Settings > Pages > Source : GitHub Actions. Chaque modification de la branche `main` met le site à jour.
Le fichier `depot.txt` contient le nom du dépôt (compte/lacrosse-en-france) : il active le lien « signaler une erreur ».
