# FuraxOS — créer et publier un paquet `.fpkg`

## 1. Un paquet, c'est quoi ?

Un `.fpkg` = une archive `tar.gz` avec 2 fichiers :

- `meta.json` — `{"name","version","arch","size","sha256","deps":[],"files":[],"description"}`
- `files.tar.gz` — l'arborescence à extraire dans `/` (ex. `usr/bin/monprog`)

Le `sha256` de `meta.json` est celui de `files.tar.gz`. `fpkg` vérifie aussi le sha256 du
fichier `.fpkg` lui-même via `<paquet>.sha256` (ou l'index du dépôt).

## 2. Devkit : recette → paquet

```sh
fpkg new monprog                 # crée monprog/ (recipe.sh + src/)
#   monprog/recipe.sh :
#     NAME="monprog"
#     VERSION="0.1"
#     DESC="ce que fait monprog"
#     DEPS=""                      # ex: "libfoo,libbar"
#     build() { install -m 755 src/hello "$DESTDIR/usr/bin/monprog"; }
fpkg build monprog               # -> monprog/monprog-0.1.fpkg (+ .sha256)
fpkg publish monprog/monprog-0.1.fpkg /chemin/du/depot   # copie + index.txt à jour
```

- `build()` installe ce qu'elle veut dans `$DESTDIR` (l'arbre du paquet). Elle peut compiler
  (`gcc`, `make`…), télécharger des sources, copier des fichiers — tout ce qui est installé
  dans `$DESTDIR` part dans le paquet.
- `DEPS` : noms de paquets `.fpkg` requis (séparés par des virgules). `fpkg install` les
  résout depuis l'index.
- `DESC` finit dans `description` du `meta.json`.

## 3. Dépôt (registry)

Un dépôt = un dossier (ou un site statique) contenant :

```
mon-depot/
  index.txt          # une ligne par paquet : nom|version|deps|sha256|fichier|description|taille
  index.txt.sha256   # sha256 de index.txt (vérifié par fpkg update)
  monprog-0.1.fpkg
  monprog-0.1.fpkg.sha256
```

`fpkg mkrepo <dossier>` (ou `fpkg publish`) régénère `index.txt` + `.sha256` à partir des
`.fpkg` présents.

Côté utilisateur, une ligne dans `/etc/fpkg/sources.list` :

```
deb https://exemple.tld/fpkg
```

puis :

```sh
sudo fpkg update
sudo fpkg install monprog
```

Un simple serveur HTTP statique suffit (nginx, GitHub Pages, catobox, etc.). Le dépôt
officiel de test est `https://github.com/furaxdev/fpkg-repo` (voir son README).

## 4. Publier dans le dépôt communautaire

1. `fpkg new monprog` → écrire la recette → `fpkg build monprog`
2. Fork de `furaxdev/fpkg-repo`
3. copier `monprog-0.1.fpkg` (+ `.sha256`) dans `packages/`
4. `sh index.sh` à la racine du dépôt (régénère `index.txt` + `index.txt.sha256`)
5. Pull Request avec : le `.fpkg`, la recette (`recipe.sh`) et une ligne de description

Règles : licence libre, pas de binaire opaque sans recette, `DEPS` déclarées, sha256 vérifié.

## 5. Convertir un paquet existant

```sh
fpkg convert monpaquet.deb            # Debian -> .fpkg
fpkg convert monpaquet.pkg.tar.zst    # Arch -> .fpkg
fpkg convert monpaquet.deb --repo /srv/fpkg   # direct dans un dépôt
```

Les binaires Debian sont liés à glibc : l'utilisateur doit lancer `sudo fpkg compat` une fois
(installe libc6 + libgcc-s1 convertis) pour qu'ils s'exécutent.


## 6. Paquets fermés (sans code source)

Un `.fpkg` ne contient **jamais** de code source : seulement `meta.json` + `files.tar.gz`
(les binaires installés). Le code source n'est donc pas nécessaire pour distribuer.

Trois façons de livrer hors-open-source :

1. **Dépôt privé/contrôlé** : l'éditeur héberge son propre dépôt (n'importe quel serveur
   HTTP statique) et le publie où il veut :
   `deb https://paquets.monentreprise.tld/furax` — l'index vérifié par `fpkg` reste public,
   les binaires restent sur son serveur. Pas de PR publique, pas de recette.
2. **Dépôt communautaire, paquet binaire** : une PR peut ne contenir que le `.fpkg` (+ `.sha256`)
   avec la mention **closed-source** et la licence. La recette n'est pas demandée ; le
   mainteneur relit le contenu avec `fpkg inspect <paquet.fpkg>` (liste des fichiers, deps,
   sha256) avant de fusionner.
3. **Signature** : chaque dépôt publie `index.txt.sha256` ; un éditeur peut en plus fournir
   son propre `index.txt` signé/distribué par DNS/hachage vérifié (prévu pour la suite).

Le devkit ne dépend pas de la recette pour publier : `fpkg publish monprog-0.1.fpkg /depot`
marche avec un paquet construit ailleurs (cargo, go, gcc, make...) — la recette reste
optionnelle, c'est juste un confort.


## 7. Modèle Debian : sources dans le dépôt (`main` / `non-free`)

- `fpkg build` produit **deux** fichiers : `monprog-0.1.fpkg` **et**
  `monprog-0.1.src.tar.gz` (la recette `recipe.sh` + `src/`).
- `fpkg publish` copie les deux dans le dépôt ; `fpkg mkrepo` met le nom du source dans la
  **8e colonne** de `index.txt` (vide = paquet fermé).
- l'utilisateur récupère la source comme avec `apt-get source` :
  ```sh
  fpkg src monprog            # télécharge monprog-0.1.src.tar.gz (+sha256) et l'extrait
  fpkg build monprog-0.1      # reconstruit le paquet depuis la source
  ```
- `main` = binaire + source (reconstructible, comme Debian main) ;
  `non-free` = binaire seul (fermé), signalé dans la PR, revu avec `fpkg inspect`.
- `recipe.sh` accepte `LICENSE="MIT"` → champ `license` du `meta.json`.
