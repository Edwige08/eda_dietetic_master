# EDA Dietetic Master : quels contenus posent le plus de difficultés aux étudiants ?

TP d'analyse exploratoire des données (séquence DATA, Ada Tech School).

**Question** : quels thèmes, quels quiz et quelles questions posent le plus de difficultés aux étudiants
de la plateforme de révision Dietetic Master (BTS Diététique et nutrition, BUT Génie biologique DN) ?

Les données sont **simulées** (l'application n'est pas en production), mais suivent exactement le schéma de la
base du projet : le notebook peut être rejoué sur un vrai export.

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) (Python est installé par uv si besoin).

```bash
uv sync
```

Dans VS Code : `Ctrl+Shift+P` → *Python: Select Interpreter* → `.venv` du projet, puis choisir ce même noyau
dans le notebook.

## Rejouer l'analyse

Ouvrir `eda_tentatives.ipynb`, puis **Restart → Run All**. Le notebook refait tout, dans l'ordre :

1. génère les 7 CSV de `data/brut/` (graine fixe : mêmes données à chaque exécution) ;
2. les recharge, contrôle leur qualité et les nettoie ;
3. explore les variables, teste les 5 hypothèses, synthétise ;
4. exporte les 3 graphiques finaux dans `figures/`.

Les CSV sont aussi versionnés : on peut les régénérer seuls avec `uv run python src/generer_donnees.py`.

## Vérifications du code

```bash
uv run pytest tests/ -v      # tests des fonctions de chargement, nettoyage et périmètre
uv run mypy src/             # types
uv run ruff check src/ tests/
```

## Contenu du dépôt

| Chemin | Contenu |
|---|---|
| `eda_tentatives.ipynb` | **Le notebook à lire** : cadrage, qualité et journal de décisions, exploration, constats, limites |
| `src/generer_donnees.py` | Génération des 7 CSV simulés (Faker + NumPy, graine 42), avec défauts de qualité injectés |
| `src/nettoyage.py` | `charger()`, `nettoyer()`, `appliquer_perimetre()` : fonctions rejouables appelées par le notebook |
| `tests/test_nettoyage.py` | Tests pytest (un test par décision de nettoyage) |
| `data/brut/` | Les 7 CSV exportés (une table par fichier), jamais modifiés |
| `figures/` | Les 3 graphiques finaux (PNG) |

## Constats principaux

Périmètre : étudiants ayant consenti, quiz publiés, année 2026-2027 ; difficulté = score médian des premières
tentatives terminées, hors tentatives de moins d'une minute.

1. En Biochimie, le score médian est inférieur de 13 points à celui des autres thèmes réunis (53 % contre 67 %).
2. Le thème le plus difficile dépend de la formation : Biochimie pour les BTS, Diététique thérapeutique pour les BUT.
3. 41 questions sur 743 sont anormalement ratées dans leur thème ; 38 d'entre elles sont rédigées avec une triple négation.
4. Les quiz de 17 à 20 questions sont abandonnés 4 fois plus souvent que ceux de 5 à 8 questions.
5. 5 % des tentatives durent moins d'une minute (réponses au hasard) : elles abaissent la moyenne, pas la médiane.

Ces constats portent sur des **données simulées** : ils valident la méthode, pas la réalité des étudiants.

## Données personnelles

Email, nom et prénom sont supprimés dès le chargement ; seuls les étudiants ayant consenti (dernier choix) sont
analysés ; les résultats sont uniquement agrégés, et aucun groupe de moins de 5 étudiants n'est diffusé.
