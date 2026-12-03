# Penser l'Espace, Déployer le Réel

**La méthode Spatial Intelligence : de l'atelier collaboratif au déploiement
terrain** — Loïc Lauréote

Ouvrage de méthode pour concevoir et animer des ateliers qui mènent de
l'idéation terrain au déploiement opérationnel de systèmes intelligents
situés (Edge AI, IoT, Spatial Intelligence). Il fait le pont entre le
Design Thinking (ancrage humain et usage), l'ingénierie système
(contraintes physiques et flux) et le prototypage rapide / déploiement
frugal (exécution concrète sans dépendance cloud lourde).

![La boucle terrain](illustrations/boucle-terrain.svg)

## Ossature de la méthode

- **La boucle terrain** : Énergie → Capteur → Transmission → Modèle →
  Trigger → Action, refermée par l'observation de l'effet sur le lieu.
- **La double temporalité** : boucle chaude (donnée chaude → trigger
  immédiat → action chaude) et boucle froide (stockage structuré → analyse
  historique et spatiale → action froide : aménagement, politique publique).
- **La matrice transversale des métiers** : six maillons × trois métiers
  (Électronique, Software, Design), remplie en atelier par des profils
  hétérogènes autour de la même grille.
- **Les matrices sectorielles** : déclinaison de la même ossature sur
  l'écologie, les villes, la santé, l'agroalimentaire et la sécurité.
- **La fusion multimodale** : capteurs physiques, textes de terrain
  (carnets, signalements), images et sons, structurés au besoin par des
  LLM, VLM ou modèles audio, se rejoignent par une clé commune (lieu,
  fenêtre, thème) pour nourrir la conscience spatiale : percevoir,
  comprendre, projeter. Chaque sortie de modèle reste une observation
  dérivée, sourcée et versionnée, jamais un ordre.
- **Le bilan E·I·M** : parce que tout tourne en local, en périphérie,
  chaque maillon est arbitré sur trois axes — le moins d'**É**nergie,
  d'**I**nformation et de **M**atière possible, et le plus local possible
  (énergie captée sur place, donnée traitée sur le nœud, matériel
  réemployé ou réparable près du lieu). Introduit en 1.5 et 2.9, il
  revient dans chaque chapitre technique, dans chaque cas sectoriel et dans
  les fiches et check-lists des annexes. Chaque dimension est sourcée
  (annexe H) : Pottie et Kaiser (2000), Shi et al. (2016) et
  Satyanarayanan (2017) pour l'énergie ; le RGPD (article 5), Masanet et
  al. (2020) et The Shift Project (2018) pour l'information ; ADEME et
  Arcep (2022), le Global E-waste Monitor 2020, Bihouix (2014) et la loi
  AGEC pour la matière.

![Bilan E·I·M](illustrations/eim.svg)

![Fusion multimodale](illustrations/fusion-multimodale.svg)

## Illustrations

Le livre est illustré de 38 schémas vectoriels : fond bleu nuit, grille
hexagonale façon H3, nœuds lumineux et accents ambrés. La couverture a sa
propre identité, distincte de l'ouvrage sur les RAG : une planche
cartographique sur fond papier, avec cadre gradué et repères de carroyage,
îlots bâtis le long des rues, cellules H3, courbes de niveau, boucles
chaude et froide, quatre témoins (mesure, texte, image, son) convergeant
vers le point « ICI », flèche du nord, échelle et cartouche E·I·M ; un
bandeau reprend la chaîne Énergie → … → Action sous le titre. Ils sont dessinés en code dans
[`figures.py`](figures.py), intégrés en vectoriel dans le PDF et exportés
en SVG dans [`illustrations/`](illustrations).

| | |
|---|---|
| ![Double boucle](illustrations/double-boucle.svg) | ![Matrice des métiers](illustrations/matrice-metiers.svg) |
| ![Matrice morphologique](illustrations/matrice-morphologique.svg) | ![Abri bus végétalisé](illustrations/abri-bus.svg) |
| ![Du nœud au quartier](illustrations/quartier.svg) | ![Matrices sectorielles](illustrations/secteurs.svg) |

Pour régénérer les SVG après une modification de `figures.py` :

```sh
.venv-pdf/bin/python -c "import build_book, figures, pathlib; build_book.register_fonts(); figures.export_svg(pathlib.Path('illustrations'))"
```

### Schémas de flux, style Mermaid

Les schémas de flux du texte (`Schéma N.M — …`) sont écrits dans un
sous-ensemble de la syntaxe [Mermaid](https://mermaid.js.org/) et dessinés
en vectoriel par [`diagrams.py`](diagrams.py), sans dépendance externe :
disposition par rangs, nœuds en boîtes arrondies, flèches orthogonales,
sous-graphes titrés.

```text
Schéma N.M — Exemple de bilan E·I·M

  flowchart LR
    I{{Information<br/>la plus utile}} --> E([Énergie<br/>la plus faible])
    E --> M[(Matière<br/>la plus légère)]:::accent
    M -. effet observé .-> I
```

Pris en charge : `flowchart LR|TB` ; formes `[ ]`, `( )`, `([ ])`, `{ }`,
`{{ }}`, `[( )]`, `(( ))` ; liens `-->`, `---`, `==>`, `-.->`, `~~~`,
`<-->` avec étiquettes `|texte|` ou `-- texte -->` ; groupes `A & B` ;
`subgraph id [Titre]` … `end` ; classes `:::accent`, `hot`, `cold`, `ok`,
`stop`, `muted`, `dark`, `note` ; `<br/>` pour une ligne de détail ; et
`%%{init: {"flowchart": {"wrappingWidth": …, "nodeSpacing": …,
"rankSpacing": …}}}%%`. Le bloc ne doit pas contenir de ligne vide.

## Plan du livre

Les sources texte sont assemblées dans cet ordre :

1. [Avant-propos, mode d'emploi, introduction et plan](Livre_Introduction.txt)
2. [Partie A — Fondements : penser l'espace](Livre_Partie_A.txt)
   (ch. 1 positionnement, 2 boucle terrain, 3 double temporalité,
   4 matrice des métiers)
3. [Partie B — La méthode d'atelier](Livre_Partie_B.txt) — chapitre
   méthodologique central (ch. 5 concevoir : Quoi, Pourquoi, Comment, Où,
   Quand ; 6 animer : règles, séquences, cartes ; 7 de l'atelier au
   prototype et au plan de déploiement)
4. [Partie C — Les briques de la boucle terrain](Livre_Partie_C.txt)
   (ch. 8 énergie, 9 calcul en périphérie, 10 capteurs, 11 transmission,
   modèle, trigger et fusion multimodale capteurs / texte / image / son,
   12 chaîne de décision sécurisée, 13 actionneurs)
5. [Partie D — Matrices sectorielles](Livre_Partie_D.txt)
   (ch. 14 écologie et abri bus végétalisé, 15 villes, 16 santé,
   17 agroalimentaire, 18 sécurité), chacun avec un encadré « Fusion
   multimodale »
6. [Partie E — Déployer et faire durer](Livre_Partie_E.txt)
   (ch. 19 équipe, 20 budget, 21 éthique et données, 22 maintenance,
   23 apprentissage continu, 24 réseau de nœuds et réplication)
7. [Annexes](Livre_Annexes.txt) : calendrier, matériel, schémas, code et
   workflows, check-lists, gabarits, glossaire, **bibliographie et sources
   méthodologiques** (Simon, Meadows, Zwicky, Weiser, Brown / IDEO, Radjou
   et al., Tiles IoT Toolkit, IoT Design Kit ; fusion et conscience
   spatiale : Hall et Llinas, JDL, Endsley, Goodchild, SONYC ; modèles :
   RAG, CLIP, LLaVA, Whisper, AudioSet ; standards SSN / SOSA,
   SensorThings, H3), registre de suivi.

Les repères « À ACTUALISER » signalent les éléments qui évoluent avec le
projet ; « RÉSULTATS TERRAIN À INSÉRER » réserve les observations non encore
disponibles. Le registre de suivi, en fin d'annexes, précise les
responsables à désigner, les déclencheurs et les preuves à réunir.

## Édition PDF

`build_book.py` génère deux fichiers :

- `Penser_l_Espace_Deployer_le_Reel.pdf` : l'édition complète
  (introduction, parties A à E, annexes) ;
- `Penser_l_Espace_Deployer_le_Reel_Extrait_Technique.pdf` : les parties
  C à E seules, pour une consultation maillon par maillon et secteur par
  secteur.

Les PDF sont versionnés à la racine du dépôt :
[édition complète](Penser_l_Espace_Deployer_le_Reel.pdf) et
[extrait technique](Penser_l_Espace_Deployer_le_Reel_Extrait_Technique.pdf).
Régénérez-les après toute modification des sources.

Le livre est mis en page pour l'impression recto verso au format A4 :
couverture en planche cartographique sans bandeau, mise en page aérée
(marges, interlignes et espacements généreux), sommaire cliquable et signets, ouverture de chaque partie sur
une page de droite, chapitres sur une nouvelle page, en-têtes courants et
numéros de page côté extérieur. Le texte est justifié avec césure
française ; les tableaux matriciels, schémas de flux, fiches
« Champ : [à compléter] », check-lists et grilles vierges offrent de
l'espace pour écrire à la main.

Pour régénérer les PDF avec les polices FreeFont (FreeSerif, FreeSans,
FreeMono) installées :

```sh
python3 -m venv .venv-pdf
.venv-pdf/bin/pip install -r requirements-pdf.txt
.venv-pdf/bin/python build_book.py
```

Les contrôles du générateur se lancent avec :

```sh
.venv-pdf/bin/python -m unittest discover -s tests
```

## Conventions des sources

Chaque fichier commence par le bloc de titre de l'ouvrage, retiré à la
génération. Le générateur reconnaît : `PARTIE X — …` suivi d'une ligne
d'accroche, `CHAPITRE N — …`, `N.M — Titre`, `Tableau N.M — …` avant un
tableau à barres verticales, `Schéma N.M — …` ou `Figure N.M — …` avant
un bloc indenté, `Illustration N.M — …` suivi d'une ligne `@clé` désignant un
schéma de `figures.py` (par exemple `@boucle-terrain`), `Encadré — Titre`,
les listes `• `, `□ `, `1. ` et les
fiches `Champ : [à compléter]`.
