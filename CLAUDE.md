# CLAUDE.md — TP Analyse exploratoire des données (EDA) · Dietetic Master

> Fichier de contexte lu par Claude dans VS Code. Il récapitule le cadrage, les outils et
> les méthodes à utiliser pour ce TP. À mettre à jour si une décision change.

---

## 1. Qui je suis et comment m'accompagner

- Étudiante en développement web (RNCP 7, Expert en architecture et développement logiciel).
- Ce dépôt est un **TP de la séquence DATA** (Ada Tech School), réalisé **en une journée**,
  à rendre à ma prof de data. Il est **indépendant** du dépôt `dietetic_master`.
- Réponds **en français** et **tutoie-moi**.
- **Guide-moi étape par étape** : une étape de la fiche méthodologique à la fois. Ne génère
  pas tout le notebook d'un coup.
- **Explique chaque choix** (outil, méthode, seuil) : je dois comprendre et pouvoir le justifier à l'oral.
- Quand plusieurs options existent, présente-les brièvement, puis recommande-en une.
- Utilise **uniquement les outils et méthodes vus en cours** (section 5), sauf si je te
  demande autre chose. Si un outil hors cours est vraiment utile, dis-le et justifie.
- Si une de mes idées pose problème (méthode, RGPD, temps), dis-le clairement.

## 2. Environnement

- **OS** : Windows · **Terminal** : Git Bash → commandes en syntaxe **bash**
- **Éditeur** : VS Code (extensions : Python, Pylance, Jupyter, Ruff)
- **Gestion du projet Python** : **uv** (pas de `pip install` global)
- **Versionnement** : Git

### Installation

```bash
cd eda_dietetic_master
uv init --bare --name eda-dietetic-master   # si --bare inconnu : uv self update
uv add pandas numpy scipy matplotlib seaborn plotly nbformat faker
uv add --dev ipykernel pytest mypy ruff pandas-stubs
mkdir -p src tests data/brut figures
touch src/__init__.py
git init
```

Dans VS Code : `Ctrl+Shift+P` → *Python: Select Interpreter* → `.venv` du projet, puis
choisir ce même noyau dans le notebook.

### Commandes utiles

```bash
uv run python src/generer_donnees.py   # (re)générer les CSV bruts
uv run pytest tests/ -v                # tests
uv run mypy src/                       # vérification des types
uv run ruff check src/ tests/          # linter
uv run ruff format src/ tests/         # formatage
```

### `.gitignore`

```
.venv/
__pycache__/
.ipynb_checkpoints/
.mypy_cache/
.ruff_cache/
.pytest_cache/
```

Les CSV de `data/brut/` sont **versionnés** (≈ 3,6 Mo au total, dont 3,1 Mo pour `reponse.csv`) : la professeure peut lancer le
notebook sans régénérer. Le script reste la référence : même graine + `uv.lock` = mêmes données.

## 3. Structure du projet

```
eda_dietetic_master/
├── CLAUDE.md                 # ce fichier
├── README.md                 # comment installer et rejouer l'analyse
├── pyproject.toml, uv.lock
├── src/
│   ├── __init__.py
│   ├── generer_donnees.py    # SCRIPT : produit les 7 CSV bruts (graine fixe)
│   └── nettoyage.py          # fonctions réutilisables : charger(), nettoyer()…
├── tests/
│   └── test_nettoyage.py     # pytest sur les fonctions de nettoyage
├── data/brut/                # 7 CSV (un par table exportée) — JAMAIS modifiés
├── figures/                  # PNG et HTML exportés
└── eda_tentatives.ipynb      # LE NOTEBOOK À RENDRE
```

Règle (jour 1) : le **script** pour ce qui doit être rejoué et testé (génération, nettoyage),
le **notebook** pour l'exploration et la présentation. Le notebook importe :
`from src.nettoyage import nettoyer`.

**Consigne du TP** : tout le travail est organisé dans le notebook, **y compris la génération
des données**. Les scripts de `src/` ne contiennent que des **fonctions** ; le notebook les
appelle **une cellule par étape** (et affiche le résultat), si bien que *Restart & Run All*
refait tout le travail dans l'ordre. `src/generer_donnees.py` garde un `main()` pour un
lancement en ligne de commande, mais le chemin principal est le notebook.

## 4. Cadrage du TP (étape 0, validé)

### Contexte
Dietetic Master est une plateforme web de révision pour les étudiants en diététique
(BTS Diététique et nutrition, BUT Génie biologique option DN) : flashcards, quiz, cas
cliniques. Des enseignants suivent leurs élèves ; une administratrice valide les contenus.
L'application n'étant pas en production, les données sont **simulées**, mais elles suivent
**exactement le schéma de la base du projet** (MLD Dietetic Master, PostgreSQL / Django) :
le notebook doit pouvoir être rejoué sur un vrai export de la base.

### Question
**Quels thèmes, quels quiz et quelles questions posent le plus de difficultés aux étudiants ?**
- Les écarts entre thèmes sont-ils les mêmes en BTS et en BUT ?
- Quelles questions concentrent les erreurs (questions peut-être mal rédigées) ?
- Quels quiz sont le plus souvent abandonnés ?

**Utilisateurs** : enseignants (quiz et questions à réécrire, thèmes à approfondir),
administratrice (contenus publiés à réexaminer), Product Owner (thèmes à prioriser).

### Jeu de données : export simulé de 7 tables (CSV, un fichier par table)

Seules les tables et colonnes **utiles à la question** sont exportées (minimisation).

| Fichier | Une ligne = | Volume | Colonnes exportées |
|---|---|---|---|
| `utilisateur.csv` | un utilisateur (étudiant, enseignant, admin) | ~270 | id, email, nom, prenom, role, formation, date_inscription, is_active |
| `consentement.csv` | un choix de consentement d'un utilisateur | ~260 | id, utilisateur_id, finalite, accorde, date_choix |
| `theme.csv` | un thème | 6 | id, libelle |
| `contenu.csv` | un contenu (paquet, quiz, cas clinique) | ~90 | id, type, titre, statut, est_contenu_de_base, date_creation, auteur_id, theme_id, version_de_id |
| `question.csv` | une question d'un quiz | ~800 | id, enonce, ordre, contenu_id |
| `tentative.csv` | une tentative d'un utilisateur sur un contenu | ~7 300 | id, date_debut, date_fin, score, utilisateur_id, contenu_id |
| `reponse.csv` | la réponse donnée à une question pendant une tentative | ~80 000 | id, est_correcte, date_reponse, tentative_id, question_id |

**Jamais exportés** : `password` (même haché), `points_experience`, `etablissement_id`,
`description`, `fiche_patient`, les tables etablissement, souscription, classe,
inscription_classe, partage_*, moderation, flashcard, choix, badge, obtention_badge.

**Clés** : toutes les colonnes `id` et `*_id` sont des **identifiants** (entiers en base) :
les lire en `"string"` (mêmes types des deux côtés des jointures) et ne jamais les inclure
dans `describe()` ou `corr()`.

**Jointures** : reponse → tentative → contenu → theme ; tentative → utilisateur ;
question → contenu ; consentement → utilisateur ; contenu.auteur_id → utilisateur.

**Période** : 01/09/2026 → 30/06/2027. Date d'export : 01/07/2027.

**Thèmes** : Biochimie, Physiologie, Physiopathologie, Alimentation du bien-portant,
Sciences des aliments, Diététique thérapeutique.

**Consentement** : la table `consentement` **n'existe pas encore dans le MLD**. Elle est
ajoutée pour ce TP (finalité `analyse_resultats`) ; à reporter dans le MLD du projet si validée.

### Variables dérivées (calculées dans le notebook, absentes de la base)
- `duree_sec` = date_fin − date_debut (en secondes).
- `terminee` = date_fin renseignée. Une tentative sans date_fin commencée plus de 24 h avant
  la date d'export est un **abandon** ; moins de 24 h : « en cours » (exclue).
- `rang_tentative` = rang de la tentative pour un même (utilisateur, contenu), par date_debut
  (`groupby(...).cumcount() + 1`).
- `nb_questions` d'un quiz = nombre de lignes de `question` pour ce contenu.
- `score_recalcule` = 100 × nb de réponses correctes / nb_questions (contrôle du `score` stocké).
- `type_auteur` = « plateforme » si est_contenu_de_base, sinon le rôle de l'auteur.

### Périmètre de l'analyse
Contenus `type == "quiz"` et `statut == "publie"` ; tentatives d'utilisateurs `role == "etudiant"`
ayant consenti. Chaque **version** d'un quiz (version_de_id) est analysée séparément, car son
contenu a changé.

### Glossaire
- **Score** : pourcentage de bonnes réponses (0 à 100), stocké dans `tentative.score`
  (unité à confirmer dans le modèle Django).
- **Abandon** : voir `terminee` ci-dessus. **Taux d'abandon** : part des tentatives abandonnées.
- **Difficulté observée d'un quiz** : score **médian** des **premières** tentatives **terminées**.
  (Médiane : robuste aux scores extrêmes. Première : refaire un quiz fait monter le score.
  Terminée : un abandon se mesure à part.)
- **Taux de réussite d'une question** : part des réponses correctes, sur les premières
  tentatives terminées.

### Hypothèses (à tester, pas à confirmer à tout prix)

| # | Hypothèse | Test |
|---|---|---|
| H1 | Biochimie = thème le plus difficile, médiane inférieure d'au moins 10 points aux autres thèmes | Médianes par thème, boxplots |
| H2 | Les écarts entre thèmes ne sont pas les mêmes en BTS et en BUT | Comparaison thème × formation |
| H3 | Au moins 1 question sur 20 a un taux de réussite anormalement bas (sous la borne basse IQR de son thème) | Taux par question, IQR, lecture des énoncés |
| H4 | Plus un quiz a de questions, plus il est abandonné | Spearman nb_questions × taux d'abandon (par quiz) |
| H5 | Des tentatives très rapides (hasard) font baisser artificiellement les scores | Nuage durée × score, Pearson vs Spearman, avec/sans |

### Données personnelles (RGPD)
- `password` n'est **jamais** exporté.
- `email`, `nom`, `prenom` : identifiants directs, inutiles → **supprimés dès le chargement**.
- Les `id` utilisateur sont des pseudonymes = **restent des données personnelles** ; gardés
  pour les jointures et les comptages.
- Scores, dates et réponses : analysés **uniquement agrégés** (par question, quiz, thème).
- Ne garder que les étudiants ayant `accorde == True` pour `analyse_resultats` (dernier
  choix en date) ; **tracer le nombre d'exclus**.
- Aucune statistique diffusée pour un groupe de **moins de 5 étudiants**.
- Traitement « analyse de la difficulté des contenus » à ajouter au registre RGPD.

## 5. Générateur de données (`src/generer_donnees.py`)

- Produit les 7 CSV de la section 4, **avec les noms de tables et de colonnes du MLD**.
- **Faker** (`Faker("fr_FR")`, `Faker.seed(42)`) pour les identités : nom, prénom, email.
- **NumPy** (`rng = np.random.default_rng(42)`) pour les comportements et les distributions.
- Respecte les contraintes du MLD (email unique, role/type/statut parmi les valeurs
  autorisées, clés étrangères valides) **sauf** pour les défauts injectés volontairement.
- Script documenté (docstrings), fonctions annotées (types), constantes en MAJUSCULES en tête.
- Écrit dans `data/brut/` ; affiche un résumé (nb de lignes par table) à la fin.
- Contenus : ~60 quiz publiés (dont une partie de contenus de base, d'autres créés par des
  enseignants), plus quelques quiz en brouillon/soumis et des paquets/cas cliniques
  (pour tester le filtre de périmètre), et 2 ou 3 quiz ayant une nouvelle version.
- Quiz de 5 à 20 questions.

### Tendances à simuler (pour que les hypothèses soient testables)
- Biochimie plus difficile (≈ −12 points).
- Effet de formation : les BUT réussissent moins bien en Diététique thérapeutique et mieux
  en Biochimie que les BTS (pour H2), avec des effectifs BTS plus nombreux.
- ~5 % des questions beaucoup plus ratées que les autres de leur thème (pour H3).
- Probabilité d'abandon croissante avec le nombre de questions.
- ~5 % de tentatives « éclair » (< 60 s) avec des scores proches du hasard.
- Score qui augmente quand un étudiant refait le même quiz.
- Activité plus faible pendant les vacances scolaires, plus forte avant les examens (mai).
- ~12 % d'étudiants sans consentement.

### Défauts de qualité à injecter (un ou plus par contrôle de la fiche)
- **Complétude** : `formation` manquante pour quelques étudiants ; `score` manquant alors que
  `date_fin` est renseignée.
- **Unicité** : tentatives en double (même utilisateur, même contenu, date_debut à 1 s près :
  double soumission) ; réponses en double (même tentative, même question).
- **Validité** : `score` > 100 ; `date_fin` antérieure à `date_debut` ; durées > 3 h
  (onglet resté ouvert : valeur **réelle** à garder et annoter).
- **Cohérence** : `score` stocké différent du score recalculé depuis `reponse` ; variantes
  d'écriture de `formation` (« BTS DN », « bts diététique et nutrition »…) ; quelques
  tentatives faites par des enseignants ; quelques tentatives sur des quiz non publiés.
- **Couverture temporelle** : quelques dates hors période ; tentatives antérieures à la
  date d'inscription ; une semaine sans données (panne simulée).

Pas de clés étrangères orphelines : les contraintes de la base les rendent impossibles.

⚠️ Le notebook ne doit **pas** coder en dur la liste de ces défauts : il doit les **détecter**
par des contrôles génériques, comme sur de vraies données.

## 6. Méthodologie EDA (fiche Ada Tech School)

### Planning de la journée (début supposé 9 h)

| Créneau | Étape | Production attendue |
|---|---|---|
| 9 h 00 – 9 h 30 | 0. Cadrer | Question, hypothèses écrites (fait, section 4) |
| 9 h 30 – 10 h 00 | Générer les données | 7 CSV dans `data/brut/` |
| 10 h 00 – 10 h 30 | 1. Inventorier | Fiche d'identité : dimensions, types, période, clés |
| 10 h 30 – 11 h 40 | 2. Contrôler la qualité | Liste des problèmes + décisions (journal) |
| 11 h 40 – 12 h 30 | 3. Explorer variable par variable | Distributions, outliers, modalités |
| **14 h 00** | **Point d'avancement** | Étapes 0 à 3 terminées |
| 14 h 00 – 15 h 10 | 4. Explorer les relations | Comparaisons de groupes, corrélations, évolutions |
| 15 h 10 – 15 h 50 | 5. Synthétiser | 3 à 5 constats chiffrés, limites |
| 15 h 50 – 16 h 30 | 6. Communiquer | 2 ou 3 graphiques + notebook commenté |

### Règles d'or
- **`df_raw` reste intact** ; tout passe par une fonction `nettoyer()` rejouable.
- **Ne rien corriger en silence** : chaque décision va dans le journal de décisions.
- **Signaler plutôt que supprimer** : colonne drapeau (`est_doublon`, `duree_suspecte`…).
- Devant une valeur suspecte : vérifier → erreur avérée : corriger/exclure et tracer →
  valeur réelle : garder et annoter → doute : garder, signaler, comparer **avec et sans**.
- `errors="coerce"` : **toujours compter** les NaN/NaT créés.

### Journal de décisions (tableau Markdown tenu dans le notebook)

| Constat | Preuve (chiffre ou code) | Décision | Impact attendu |
|---|---|---|---|
| ex. 80 tentatives en double | `duplicated(subset=[...])` → 80 | Supprimées dans `nettoyer()` | ~1 % de lignes en moins |

### Les 5 contrôles qualité (étape 2)
Complétude (`isna().sum()`), unicité (`duplicated()`), validité (bornes, modalités
possibles), cohérence (`str.strip().str.lower()`, `value_counts()`, unités), couverture
temporelle (min/max, trous via `resample`).

### Repères statistiques
- Toujours **moyenne ET médiane** ; si elles divergent → distribution asymétrique ou outliers.
- Outliers : **1,5 × IQR** (robuste, référence boxplot) ou **|z| > 3** (suppose une loi normale).
- Corrélations : **Pearson** (linéaire) **et Spearman** (rangs, robuste) ; s'ils divergent,
  chercher pourquoi. |r| > 0,7 fort · 0,4–0,7 modéré · < 0,4 faible.
- **Jamais de corrélation sur des identifiants.**
- **Toujours vérifier par segment** (ici : par année d'étude) : une tendance globale peut s'inverser.
- **Corrélation ≠ causalité** : formuler une hypothèse, pas un fait.

### Constats (étape 5)
Une phrase par constat : **[sujet] + [verbe d'écart ou de changement] + [de combien] + [où / quand]**.
Ex. : « En biochimie, le score médian de première tentative est inférieur de 14 points à celui
des autres thèmes sur l'année 2026-2027. »
Test de solidité : et si c'était une erreur de données ? (comptages, définition de la
grandeur, traitement des outliers vérifiés ?)

## 7. Outils vus en cours (à privilégier)

### Python (jours 1–2)
- PEP 8, nommage explicite en français, imports ordonnés (standard → tiers → locaux).
- `pathlib.Path` pour les chemins ; annotations de types ; docstrings.
- Exceptions personnalisées si utile (ex. `ErreurDonnees(ValueError)`).
- Tests **pytest** (un `assert` par test, nom qui décrit l'intention, fixtures `tmp_path`)
  et **mypy**.

### NumPy / pandas (jours 3–4)
- Lecture : `pd.read_csv(..., dtype={"id": "string", "utilisateur_id": "string", ...}, parse_dates=[...])`.
- Inventaire : `shape`, `dtypes`, `info()`, `describe()`, `head()`, `nunique()`, `value_counts()`.
- Dates : `pd.to_datetime(..., errors="coerce")`, `.dt.month`, `.dt.day_of_week`, `set_index`.
- Jointures : `merge(..., validate="many_to_one", indicator=True)` (contrôle les clés).
- Agrégats : `groupby().agg()`, `groupby().cumcount()`, `pivot_table`, `crosstab`, `nlargest`/`nsmallest`.
- Temps : `resample("W")`, `rolling(4)`, `shift`, `diff`.
- Stats : `quantile`, `between`, `clip`, `corr(method="pearson" | "spearman")`,
  `scipy.stats.zscore`.

### Visualisation (jours 4–5)
Style à placer **une fois** en tête du notebook :

```python
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams.update({
    "figure.dpi": 120, "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25,
    "axes.titlelocation": "left", "axes.titleweight": "bold",
})
sns.set_theme(style="whitegrid", palette="colorblind")
```

- **Exploration** : seaborn (`histplot`, `boxplot`, `heatmap`, `scatterplot`, `relplot(col=)`)
  ou `plotly.express`. Graphiques jetables, en annexe.
- **Graphiques finaux (2 ou 3 max)** : matplotlib (statique, PNG) ou Plotly (interactif, HTML).
- Export : `fig.savefig("figures/message_public.png", dpi=200, bbox_inches="tight")` ;
  `fig.write_html("figures/x.html", include_plotlyjs="cdn")`.

### Les 5 étapes du bon graphique (checklist)
1. Message en une phrase, que je crois vrai.
2. Public et décision attendue connus.
3. Type adapté : comparer → barres triées (base 0) · distribuer → histogramme/boxplot ·
   relier → nuage de points · croiser → heatmap · évolution → courbe.
4. Une couleur d'accent + gris, ≤ 7 couleurs, palette daltonienne, jamais rouge/vert seuls,
   texte lisible, catégories triées.
5. **Titre = message** (pas la variable), sous-titre = périmètre/unité/période, annotation du
   point clé, étiquettes directes, **source** (« Données synthétiques, Dietetic Master, 2026-2027 »).
   Il doit se comprendre seul en 5 secondes.

## 8. Plan du notebook à rendre

1. Contexte et question(s) — reprend la section 4
2. Présentation des données : source, période, taille, glossaire
3. Qualité et décisions : problèmes trouvés, journal de décisions
4. Constats clés : 3 à 5 phrases chiffrées, avec leurs graphiques
5. Hypothèses (confirmées ou non), limites, suites envisagées
6. Annexes : exploration détaillée

Une section Markdown par grande étape. Pas de variable globale modifiée dans plusieurs cellules.
**Relecture finale : Kernel → Restart & Run All doit passer sans erreur, de haut en bas.**

## 9. Pièges à éviter

| Piège | Parade |
|---|---|
| Analyser sans savoir ce qu'est une ligne | Section 4 : une ligne par table, granularités différentes (tentative ≠ réponse) |
| Dates ou nombres lus comme du texte | `dtypes`, `to_datetime`, `to_numeric(errors="coerce")` |
| Identifiants lus comme des nombres | `dtype="string"` à la lecture, exclus de `describe()` et `corr()` |
| Compter deux fois après une jointure | `merge(validate=...)`, comparer le nb de lignes avant/après |
| Prendre les tentatives d'enseignants ou les brouillons | Filtres de périmètre (section 4) |
| `coerce` qui cache le problème | Compter les NaN/NaT créés |
| Supprimer les outliers par réflexe | Vérifier, signaler, comparer avec et sans |
| Moyenne sur une distribution étalée | Médiane + histogramme |
| Mesurer la difficulté sur toutes les tentatives | Premières tentatives terminées seulement |
| Mélanger les années d'étude | Analyser par segment |
| Conclure à une cause | Formuler une hypothèse |
| Écraser les données brutes | `df_raw` intact, `nettoyer()` rejouable |
| Notebook non reproductible | Restart & Run All |
| Diffuser un chiffre sur < 5 étudiants | Filtrer les petits groupes |

## 10. Livrables

- `eda_tentatives.ipynb` reproductible et commenté
- 3 à 5 constats chiffrés en une phrase
- Journal des problèmes de qualité et des décisions
- 2 ou 3 graphiques explicatifs dans `figures/`
- `README.md` : installation (`uv sync`), génération, lancement du notebook