"""Génère un export simulé de la base Dietetic Master (7 tables CSV).

Les données sont fictives mais suivent le schéma du MLD (noms de tables et de colonnes).
Elles contiennent :
- des tendances volontaires, pour que les hypothèses H1 à H5 soient testables ;
- des défauts de qualité volontaires, pour l'étape « contrôler la qualité ».

Reproductibilité : même graine + mêmes versions de bibliothèques (uv.lock) = mêmes fichiers.

Usage :
    uv run python src/generer_donnees.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# --- Reproductibilité -------------------------------------------------------------------
GRAINE = 42

# --- Chemins ------------------------------------------------------------------------------
RACINE_PROJET = Path(__file__).resolve().parent.parent
DOSSIER_SORTIE = RACINE_PROJET / "data" / "brut"

# --- Période couverte ---------------------------------------------------------------------
DEBUT_PERIODE = pd.Timestamp("2026-09-01")
FIN_PERIODE = pd.Timestamp("2027-06-30 23:59:59")
DATE_EXPORT = pd.Timestamp("2027-07-01")

# --- Référentiels (valeurs autorisées par le MLD) -----------------------------------------
THEMES = [
    "Biochimie",
    "Physiologie",
    "Physiopathologie",
    "Alimentation du bien-portant",
    "Sciences des aliments",
    "Diététique thérapeutique",
]
ROLES = ["etudiant", "enseignant", "admin"]
FORMATIONS = ["BTS Diététique et nutrition", "BUT Génie biologique DN"]
TYPES_CONTENU = ["paquet", "quiz", "cas_clinique"]
STATUTS_CONTENU = ["brouillon", "soumis", "publie"]
FINALITE_CONSENTEMENT = "analyse_resultats"

# Colonnes exportées par table : noms et ordre du MLD (minimisation RGPD : rien d'autre).
COLONNES_MLD: dict[str, list[str]] = {
    "utilisateur": [
        "id",
        "email",
        "nom",
        "prenom",
        "role",
        "formation",
        "date_inscription",
        "is_active",
    ],
    "consentement": ["id", "utilisateur_id", "finalite", "accorde", "date_choix"],
    "theme": ["id", "libelle"],
    "contenu": [
        "id",
        "type",
        "titre",
        "statut",
        "est_contenu_de_base",
        "date_creation",
        "auteur_id",
        "theme_id",
        "version_de_id",
    ],
    "question": ["id", "enonce", "ordre", "contenu_id"],
    "tentative": [
        "id",
        "date_debut",
        "date_fin",
        "score",
        "utilisateur_id",
        "contenu_id",
    ],
    "reponse": ["id", "est_correcte", "date_reponse", "tentative_id", "question_id"],
}

# --- Volumes ------------------------------------------------------------------------------
NB_ETUDIANTS = 250
PART_ETUDIANTS_BTS = 0.70  # BTS plus nombreux que BUT
NB_ENSEIGNANTS = 15
NB_ADMINS = 1
NB_QUIZ_PUBLIES = 60
NB_QUESTIONS_MIN = 5
NB_QUESTIONS_MAX = 20

# --- Utilisateurs et consentements --------------------------------------------------------
# La plupart des étudiants s'inscrivent à la rentrée, les autres jusqu'en mars.
FIN_RENTREE = DEBUT_PERIODE + pd.Timedelta(days=21)
FIN_INSCRIPTIONS = pd.Timestamp("2027-03-31")
PART_INSCRIPTIONS_TARDIVES = 0.20
PART_COMPTES_INACTIFS = 0.03
PART_REFUS_CONSENTEMENT = 0.12
# Étudiants qui modifient leur choix en cours d'année : moitié accord → refus,
# moitié refus → accord (la part finale de refus reste ≈ PART_REFUS_CONSENTEMENT).
NB_CHANGEMENTS_AVIS = 10

# --- Contenus -------------------------------------------------------------------------------
PART_QUIZ_DE_BASE = 0.40  # quiz fournis par la plateforme ; les autres : enseignants
NB_QUIZ_BROUILLON = 4  # hors périmètre : sert à tester le filtre statut == "publie"
NB_QUIZ_SOUMIS = 3
NB_PAQUETS = 12  # hors périmètre : sert à tester le filtre type == "quiz"
NB_CAS_CLINIQUES = 8
NB_QUIZ_NOUVELLE_VERSION = 3  # quiz réécrits en cours d'année (version_de_id)
# Périodes de création : contenus de base l'été ; contenus d'enseignants au 1er trimestre
# (sinon peu de quiz disponibles à la rentrée et une activité artificiellement faible).
CREATION_CONTENUS_DE_BASE = (pd.Timestamp("2026-06-01"), pd.Timestamp("2026-08-31"))
CREATION_CONTENUS_ENSEIGNANTS = (pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-15"))

# --- Questions --------------------------------------------------------------------------
# Nombre de questions tiré entre 5 et 20, avec des poids décroissants (3 → 1) :
# un quiz de 5 questions est 3 fois plus fréquent qu'un quiz de 20 (~11 en moyenne).
# Toute la plage 5-20 est représentée, ce qui rend H4 (longueur × abandon) testable.
POIDS_NB_QUESTIONS = np.linspace(3, 1, NB_QUESTIONS_MAX - NB_QUESTIONS_MIN + 1)
# Difficulté cachée de chaque question (sur l'échelle logit, utilisée à la sous-étape 4) :
# 0 = question « normale » ; négatif = plus ratée. Jamais exportée dans les CSV.
ECART_TYPE_DIFFICULTE = 0.40
PART_QUESTIONS_DIFFICILES = 0.05  # pour H3 : questions beaucoup plus ratées
DECALAGE_QUESTION_DIFFICILE = -1.8

NOTIONS_PAR_THEME: dict[str, list[str]] = {
    "Biochimie": [
        "la glycolyse",
        "le cycle de Krebs",
        "les acides aminés essentiels",
        "les lipoprotéines",
        "la bêta-oxydation",
        "les enzymes digestives",
    ],
    "Physiologie": [
        "la digestion des glucides",
        "l'absorption intestinale",
        "la régulation de la glycémie",
        "le rôle du foie",
        "la filtration rénale",
        "la sécrétion biliaire",
    ],
    "Physiopathologie": [
        "le diabète de type 2",
        "l'insuffisance rénale chronique",
        "la maladie cœliaque",
        "l'hypertension artérielle",
        "la dénutrition",
        "les dyslipidémies",
    ],
    "Alimentation du bien-portant": [
        "les besoins énergétiques de l'adulte",
        "les repères du PNNS",
        "l'alimentation de la femme enceinte",
        "les besoins de la personne âgée",
        "l'équilibre alimentaire",
        "les apports en calcium",
    ],
    "Sciences des aliments": [
        "la réaction de Maillard",
        "la conservation par le froid",
        "les additifs alimentaires",
        "la composition du lait",
        "les fibres alimentaires",
        "les allergènes à déclaration obligatoire",
    ],
    "Diététique thérapeutique": [
        "le régime hyposodé",
        "l'alimentation entérale",
        "le régime sans gluten",
        "la prise en charge de l'obésité",
        "les textures modifiées",
        "le régime hypoprotidique",
    ],
}
MODELES_ENONCE = [
    "Que faut-il retenir concernant {notion} ?",
    "Parmi les propositions suivantes, laquelle décrit correctement {notion} ?",
    "Quelle affirmation concernant {notion} est exacte ?",
    "Quelle situation clinique illustre le mieux {notion} ?",
]
# Énoncé volontairement ambigu (double négation) pour les questions « difficiles » :
# à la lecture des énoncés (H3), on doit pouvoir soupçonner une question mal rédigée.
MODELE_ENONCE_AMBIGU = (
    "Parmi les propositions suivantes, laquelle n'est pas inexacte "
    "concernant {notion}, sauf exception ?"
)

# --- Tentatives : qui, quoi, quand ----------------------------------------------------
NB_QUIZ_MOYEN_PAR_ETUDIANT = 24  # nb moyen de quiz différents tentés par un étudiant
PROBA_REFAIRE = 0.25  # proba de refaire un quiz après une tentative
DELAI_MOYEN_AVANT_REFAIRE_JOURS = 10
NB_TENTATIVES_MAX_PAR_QUIZ = 4
# Saisonnalité : poids relatif d'un jour (1 = jour de cours ordinaire).
VACANCES = [  # vacances scolaires 2026-2027 (dates approximatives)
    ("2026-10-17", "2026-11-01"),
    ("2026-12-19", "2027-01-03"),
    ("2027-02-13", "2027-02-28"),
    ("2027-04-10", "2027-04-25"),
]
POIDS_VACANCES = 0.3
DEBUT_REVISIONS = "2027-05-01"  # révisions avant les examens (mai - début juin)
FIN_REVISIONS = "2027-06-10"
POIDS_REVISIONS = 2.0
POIDS_APRES_EXAMENS = 0.4
POIDS_WEEKEND = 0.6
# Heure de début : surtout en fin d'après-midi et le soir (poids par heure, 0 h → 23 h).
POIDS_HEURES = np.array(
    [1, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 5, 6, 5, 5, 6, 8, 10, 12, 12, 11, 9, 6, 3],
    dtype=float,
)

# --- Réponses : probabilité de bonne réponse (échelle logit) -------------------------
# logit(p) = base + niveau de l'étudiant + effet du thème + effet BUT × thème
#          + bonus si le quiz est refait + difficulté de la question
# (logit : l'échelle où les effets s'additionnent ; p = 1 / (1 + exp(-logit)) reste
#  toujours entre 0 et 1.)
LOGIT_BASE = 0.8  # ≈ 69 % de bonnes réponses pour un étudiant moyen
ECART_TYPE_NIVEAU_ETUDIANT = 0.5
EFFET_THEME = {  # H1 : Biochimie nettement plus difficile (≈ -12 points)
    "Biochimie": -0.65,
    "Physiologie": 0.0,
    "Physiopathologie": -0.10,
    "Alimentation du bien-portant": 0.25,
    "Sciences des aliments": 0.10,
    "Diététique thérapeutique": -0.05,
}
EFFET_BUT_PAR_THEME = {  # H2 : écarts entre thèmes différents en BUT
    "Biochimie": 0.40,  # les BUT (génie biologique) sont meilleurs en biochimie…
    "Diététique thérapeutique": -0.50,  # … et moins bons en diététique thérapeutique
}
BONUS_PAR_TENTATIVE_REFAITE = 0.35  # refaire un quiz fait monter le score
# H5 : tentatives « éclair », réponses au hasard (QCM à 4 choix → 25 %).
PART_TENTATIVES_ECLAIR = 0.05
PROBA_HASARD = 0.25
DUREE_MEDIANE_PAR_QUESTION_SEC = 35
# H4 : probabilité d'abandon croissante avec le nombre de questions
# (≈ 4 % pour 5 questions, ≈ 20 % pour 20 questions).
LOGIT_ABANDON_BASE = -3.2
HAUSSE_LOGIT_ABANDON_PAR_QUESTION = 0.12

# --- Défauts de qualité injectés (sous-étape 5) ----------------------------------------
# Nombre de lignes touchées par chaque défaut. Volontairement faible (≈ 1 % au total).
NB_DEFAUTS = {
    # Complétude
    "etudiants_sans_formation": 5,
    "tentatives_score_manquant": 15,
    # Unicité
    "tentatives_en_double": 40,
    "reponses_en_double": 150,
    # Validité
    "tentatives_score_sup_100": 8,
    "tentatives_fin_avant_debut": 6,
    "tentatives_duree_sup_3h": 20,  # valeur réelle (onglet resté ouvert)
    # Cohérence
    "tentatives_score_incoherent": 25,
    "etudiants_formation_mal_ecrite": 30,
    "tentatives_enseignants": 20,
    "tentatives_quiz_non_publies": 12,
    # Couverture temporelle
    "tentatives_hors_periode": 8,
    "tentatives_avant_inscription": 10,
}
SEMAINE_PANNE = ("2027-03-08", "2027-03-14")  # une semaine de cours, hors vacances
VARIANTES_FORMATION = {
    FORMATIONS[0]: [
        "BTS DN",
        "bts diététique et nutrition",
        " BTS Diététique et nutrition ",
        "BTS Dietetique et nutrition",
    ],
    FORMATIONS[1]: [
        "BUT GB DN",
        "but génie biologique dn",
        "BUT Génie Biologique DN ",
    ],
}


def creer_generateurs(graine: int = GRAINE) -> tuple[np.random.Generator, Faker]:
    """Crée les deux générateurs aléatoires, initialisés avec la même graine.

    - NumPy : comportements et distributions (scores, durées, abandons…).
    - Faker : identités réalistes en français (nom, prénom, email).
    """
    rng = np.random.default_rng(graine)
    Faker.seed(graine)
    faux = Faker("fr_FR")
    return rng, faux


def tirer_dates(
    rng: np.random.Generator, debut: pd.Timestamp, fin: pd.Timestamp, taille: int
) -> pd.Series:
    """Tire `taille` dates-heures uniformément entre `debut` et `fin` (à la seconde)."""
    etendue_sec = int((fin - debut).total_seconds())
    secondes = rng.integers(0, etendue_sec, size=taille)
    return pd.Series(debut + pd.to_timedelta(secondes, unit="s"))


def generer_utilisateurs(rng: np.random.Generator, faux: Faker) -> pd.DataFrame:
    """Génère la table `utilisateur` : admin, enseignants et étudiants.

    - `formation` n'est renseignée que pour les étudiants (BTS majoritaires).
    - Étudiants : inscription surtout à la rentrée, quelques inscriptions tardives.
    - Personnel (admin, enseignants) : inscrit avant le début de l'année.
    """
    roles = np.array(
        ["admin"] * NB_ADMINS
        + ["enseignant"] * NB_ENSEIGNANTS
        + ["etudiant"] * NB_ETUDIANTS
    )
    nb = len(roles)
    est_etudiant = roles == "etudiant"

    formation = np.where(
        rng.random(nb) < PART_ETUDIANTS_BTS, FORMATIONS[0], FORMATIONS[1]
    )

    inscription_rentree = tirer_dates(rng, DEBUT_PERIODE, FIN_RENTREE, nb)
    inscription_tardive = tirer_dates(rng, FIN_RENTREE, FIN_INSCRIPTIONS, nb)
    inscription_personnel = tirer_dates(
        rng, DEBUT_PERIODE - pd.Timedelta(days=120), DEBUT_PERIODE, nb
    )
    inscrit_tard = rng.random(nb) < PART_INSCRIPTIONS_TARDIVES
    date_inscription = np.where(
        est_etudiant,
        np.where(inscrit_tard, inscription_tardive, inscription_rentree),
        inscription_personnel,
    )

    est_inactif = est_etudiant & (rng.random(nb) < PART_COMPTES_INACTIFS)

    return pd.DataFrame(
        {
            "id": np.arange(1, nb + 1),
            "email": [faux.unique.email() for _ in range(nb)],  # unique, comme en base
            "nom": [faux.last_name() for _ in range(nb)],
            "prenom": [faux.first_name() for _ in range(nb)],
            "role": roles,
            # Formation vide (NaN) pour l'admin et les enseignants.
            "formation": pd.Series(formation).where(est_etudiant),
            "date_inscription": pd.to_datetime(date_inscription),
            "is_active": ~est_inactif,
        }
    )


def generer_consentements(
    rng: np.random.Generator, utilisateurs: pd.DataFrame
) -> pd.DataFrame:
    """Génère la table `consentement` (finalité `analyse_resultats`), étudiants seulement.

    - Chaque étudiant fait un premier choix juste après son inscription (~12 % de refus).
    - Quelques étudiants changent d'avis plus tard : une seconde ligne, de valeur inverse
      (autant d'accords devenus refus que de refus devenus accords).
      C'est le **dernier choix en date** qui compte pour l'analyse.
    """
    etudiants = utilisateurs[utilisateurs["role"] == "etudiant"]
    nb = len(etudiants)

    # Premier choix : 30 s à 10 min après l'inscription.
    delai_premier_choix = pd.to_timedelta(rng.integers(30, 600, nb), unit="s")
    premiers_choix = pd.DataFrame(
        {
            "utilisateur_id": etudiants["id"].to_numpy(),
            "finalite": FINALITE_CONSENTEMENT,
            "accorde": rng.random(nb) >= PART_REFUS_CONSENTEMENT,
            "date_choix": etudiants["date_inscription"].to_numpy()
            + delai_premier_choix,
        }
    )

    accords = np.flatnonzero(premiers_choix["accorde"])
    refus = np.flatnonzero(~premiers_choix["accorde"])
    moitie = NB_CHANGEMENTS_AVIS // 2
    lignes_changees = np.concatenate(
        [
            rng.choice(accords, size=moitie, replace=False),
            rng.choice(refus, size=NB_CHANGEMENTS_AVIS - moitie, replace=False),
        ]
    )
    changements = premiers_choix.iloc[lignes_changees].copy()
    changements["accorde"] = ~changements["accorde"]
    changements["date_choix"] += pd.to_timedelta(
        rng.integers(7, 90, NB_CHANGEMENTS_AVIS), unit="D"
    )  # 7 à 90 jours plus tard : reste dans la période

    consentements = (
        pd.concat([premiers_choix, changements])
        .sort_values("date_choix")
        .reset_index(drop=True)
    )
    consentements.insert(0, "id", np.arange(1, len(consentements) + 1))
    return consentements


def generer_themes() -> pd.DataFrame:
    """Génère la table `theme` : les 6 thèmes du référentiel (aucun hasard)."""
    return pd.DataFrame({"id": np.arange(1, len(THEMES) + 1), "libelle": THEMES})


def generer_contenus(
    rng: np.random.Generator, utilisateurs: pd.DataFrame, themes: pd.DataFrame
) -> pd.DataFrame:
    """Génère la table `contenu` : quiz, paquets de flashcards et cas cliniques.

    - 60 quiz publiés, répartis à parts égales entre les 6 thèmes ; ~40 % sont des
      contenus de base (auteur : admin, créés l'été avant la rentrée), les autres
      sont créés par des enseignants entre août et mi-novembre.
    - Hors périmètre de l'analyse, pour tester les filtres : quiz en brouillon ou
      soumis, paquets et cas cliniques.
    - Quelques quiz publiés ont une nouvelle version (ligne qui pointe vers
      l'original par `version_de_id`), créée 2 à 5 mois après l'original.
    """
    id_admin = utilisateurs.loc[utilisateurs["role"] == "admin", "id"].to_numpy()
    ids_enseignants = utilisateurs.loc[
        utilisateurs["role"] == "enseignant", "id"
    ].to_numpy()

    # (type, statut, nombre) de chaque famille de contenus.
    familles = [
        ("quiz", "publie", NB_QUIZ_PUBLIES),
        ("quiz", "brouillon", NB_QUIZ_BROUILLON),
        ("quiz", "soumis", NB_QUIZ_SOUMIS),
        ("paquet", "publie", NB_PAQUETS),
        ("cas_clinique", "publie", NB_CAS_CLINIQUES),
    ]
    morceaux = []
    for type_contenu, statut, nb in familles:
        # Thèmes à tour de rôle : 60 quiz publiés → 10 par thème.
        theme_id = np.resize(themes["id"].to_numpy(), nb)
        # Brouillons et soumis : forcément créés par des enseignants.
        de_base = (statut == "publie") & (rng.random(nb) < PART_QUIZ_DE_BASE)
        auteur_id = np.where(de_base, id_admin[0], rng.choice(ids_enseignants, nb))
        date_creation = np.where(
            de_base,
            tirer_dates(rng, *CREATION_CONTENUS_DE_BASE, nb),
            tirer_dates(rng, *CREATION_CONTENUS_ENSEIGNANTS, nb),
        )
        morceaux.append(
            pd.DataFrame(
                {
                    "type": type_contenu,
                    "statut": statut,
                    "est_contenu_de_base": de_base,
                    "date_creation": pd.to_datetime(date_creation),
                    "auteur_id": auteur_id,
                    "theme_id": theme_id,
                }
            )
        )

    # Les id suivent l'ordre de création, comme une clé auto-incrémentée en base.
    originaux = pd.concat(morceaux).sort_values("date_creation").reset_index(drop=True)
    originaux.insert(0, "id", np.arange(1, len(originaux) + 1))

    # Titre : « Quiz – Biochimie n°3 », numéroté par (type, thème).
    prefixes = {"quiz": "Quiz", "paquet": "Flashcards", "cas_clinique": "Cas clinique"}
    libelles = originaux["theme_id"].map(themes.set_index("id")["libelle"])
    numero = originaux.groupby(["type", "theme_id"]).cumcount() + 1
    originaux["titre"] = (
        originaux["type"].map(prefixes) + " – " + libelles + " n°" + numero.astype(str)
    )
    originaux["version_de_id"] = pd.NA

    # Nouvelles versions de quelques quiz publiés.
    quiz_publies = originaux[
        (originaux["type"] == "quiz") & (originaux["statut"] == "publie")
    ]
    lignes_reecrites = rng.choice(
        len(quiz_publies), size=NB_QUIZ_NOUVELLE_VERSION, replace=False
    )
    versions = quiz_publies.iloc[lignes_reecrites].copy()
    versions["version_de_id"] = versions["id"]
    versions["titre"] = versions["titre"] + " (v2)"
    versions["date_creation"] += pd.to_timedelta(
        rng.integers(60, 150, NB_QUIZ_NOUVELLE_VERSION), unit="D"
    )
    versions["id"] = np.arange(
        len(originaux) + 1, len(originaux) + NB_QUIZ_NOUVELLE_VERSION + 1
    )

    contenus = pd.concat([originaux, versions], ignore_index=True)
    contenus["version_de_id"] = contenus["version_de_id"].astype("Int64")
    colonnes_mld = [
        "id",
        "type",
        "titre",
        "statut",
        "est_contenu_de_base",
        "date_creation",
        "auteur_id",
        "theme_id",
        "version_de_id",
    ]
    return contenus[colonnes_mld]


def generer_questions(
    rng: np.random.Generator, contenus: pd.DataFrame, themes: pd.DataFrame
) -> pd.DataFrame:
    """Génère la table `question` : les questions de chaque quiz (tous statuts).

    Ajoute une colonne `difficulte_simulee`, **absente de la base** : elle sert
    seulement à simuler les réponses (sous-étape 4) et ne sera pas écrite dans le CSV.
    ~5 % des questions sont beaucoup plus difficiles, avec un énoncé ambigu.
    """
    quiz = contenus[contenus["type"] == "quiz"]
    nb_questions = rng.choice(
        np.arange(NB_QUESTIONS_MIN, NB_QUESTIONS_MAX + 1),
        size=len(quiz),
        p=POIDS_NB_QUESTIONS / POIDS_NB_QUESTIONS.sum(),
    )

    questions = pd.DataFrame(
        {
            "contenu_id": np.repeat(quiz["id"].to_numpy(), nb_questions),
            "theme_id": np.repeat(quiz["theme_id"].to_numpy(), nb_questions),
        }
    )
    questions["ordre"] = questions.groupby("contenu_id").cumcount() + 1
    nb = len(questions)

    est_difficile = rng.random(nb) < PART_QUESTIONS_DIFFICILES
    questions["difficulte_simulee"] = rng.normal(
        0, ECART_TYPE_DIFFICULTE, nb
    ) + np.where(est_difficile, DECALAGE_QUESTION_DIFFICILE, 0.0)

    libelles = questions["theme_id"].map(themes.set_index("id")["libelle"])
    enonces = []
    for libelle, difficile in zip(libelles, est_difficile, strict=True):
        notion = rng.choice(NOTIONS_PAR_THEME[libelle])
        modele = MODELE_ENONCE_AMBIGU if difficile else rng.choice(MODELES_ENONCE)
        enonces.append(modele.format(notion=notion))
    questions["enonce"] = enonces

    questions.insert(0, "id", np.arange(1, nb + 1))
    return questions[["id", "enonce", "ordre", "contenu_id", "difficulte_simulee"]]


def logistique(x: np.ndarray) -> np.ndarray:
    """Transforme un logit (de -∞ à +∞) en probabilité (entre 0 et 1)."""
    return 1 / (1 + np.exp(-x))


def calculer_poids_journaliers() -> pd.Series:
    """Poids relatif de chaque jour de la période (saisonnalité de l'activité).

    Vacances : activité faible ; mai - début juin : révisions, activité forte ;
    après les examens : activité faible ; week-end : un peu moins d'activité.
    """
    jours = pd.date_range(DEBUT_PERIODE, FIN_PERIODE.normalize(), freq="D")
    poids = pd.Series(1.0, index=jours)
    for debut, fin in VACANCES:
        poids.loc[debut:fin] = POIDS_VACANCES
    poids.loc[DEBUT_REVISIONS:FIN_REVISIONS] = POIDS_REVISIONS
    poids.loc[pd.Timestamp(FIN_REVISIONS) + pd.Timedelta(days=1) :] = (
        POIDS_APRES_EXAMENS
    )
    poids[jours.day_of_week >= 5] *= POIDS_WEEKEND  # 5 = samedi, 6 = dimanche
    return poids


def tirer_dates_saisonnieres(
    rng: np.random.Generator,
    debuts: pd.Series,
    fins: pd.Series,
    poids_jours: pd.Series,
) -> pd.Series:
    """Tire une date-heure entre `debuts[i]` et `fins[i]`, en suivant la saisonnalité.

    Principe : on met les poids des jours bout à bout (somme cumulée), on tire un
    nombre au hasard dans la portion qui correspond à [début, fin], et on regarde
    dans quel jour il tombe. Un jour de poids 2 a deux fois plus de chances d'être tiré.
    """
    jours = poids_jours.index
    cumul = np.concatenate([[0.0], np.cumsum(poids_jours.to_numpy())])
    i_debut = jours.searchsorted(debuts.dt.normalize())
    i_fin = jours.searchsorted(fins.dt.normalize())
    tirage = rng.uniform(cumul[i_debut], cumul[i_fin + 1])
    i_jour = np.searchsorted(cumul, tirage, side="right") - 1

    heure = rng.choice(24, size=len(debuts), p=POIDS_HEURES / POIDS_HEURES.sum())
    secondes = heure * 3600 + rng.integers(0, 3600, len(debuts))
    dates = pd.Series(
        jours[i_jour] + pd.to_timedelta(secondes, unit="s"), index=debuts.index
    )
    # Le jour de l'inscription, on ne peut pas commencer avant l'heure d'inscription.
    return dates.where(dates >= debuts, debuts)


def planifier_tentatives(
    rng: np.random.Generator, utilisateurs: pd.DataFrame, contenus: pd.DataFrame
) -> pd.DataFrame:
    """Décide qui tente quel quiz publié, et quand (sans encore les réponses).

    - Chaque étudiant tente un nombre variable de quiz différents (certains sont
      très actifs, d'autres peu : loi gamma-Poisson).
    - Une tentative n'est possible qu'après l'inscription de l'étudiant et la création
      du quiz ; un quiz remplacé par une v2 n'est plus tenté après la sortie de la v2.
    - Après chaque tentative, l'étudiant refait le quiz avec une proba PROBA_REFAIRE.
    Renvoie une ligne par tentative, avec `rang` (1 = première tentative).
    """
    etudiants = utilisateurs[utilisateurs["role"] == "etudiant"].reset_index(drop=True)
    quiz = contenus[
        (contenus["type"] == "quiz") & (contenus["statut"] == "publie")
    ].reset_index(drop=True)
    versions = contenus.dropna(subset=["version_de_id"])
    date_remplacement = quiz["id"].map(
        versions.set_index("version_de_id")["date_creation"]
    )
    fin_disponibilite = date_remplacement.fillna(FIN_PERIODE)

    activite = rng.gamma(3, NB_QUIZ_MOYEN_PAR_ETUDIANT / 3, len(etudiants))
    nb_quiz_tentes = np.minimum(rng.poisson(activite), len(quiz))
    i_etudiant = np.repeat(np.arange(len(etudiants)), nb_quiz_tentes)
    i_quiz = np.concatenate(
        [rng.choice(len(quiz), size=k, replace=False) for k in nb_quiz_tentes]
    )

    debut_possible = np.maximum(
        etudiants["date_inscription"].to_numpy()[i_etudiant],
        quiz["date_creation"].to_numpy()[i_quiz],
    )
    premieres = pd.DataFrame(
        {
            "utilisateur_id": etudiants["id"].to_numpy()[i_etudiant],
            "contenu_id": quiz["id"].to_numpy()[i_quiz],
            "debut_possible": np.maximum(debut_possible, DEBUT_PERIODE.to_datetime64()),
            "fin_possible": fin_disponibilite.to_numpy()[i_quiz],
            "rang": 1,
        }
    )
    # Fenêtre vide (ex. étudiant inscrit après le remplacement du quiz) : pas de tentative.
    premieres = premieres[premieres["debut_possible"] < premieres["fin_possible"]]
    premieres = premieres.reset_index(drop=True)
    premieres["date_debut"] = tirer_dates_saisonnieres(
        rng,
        premieres["debut_possible"],
        premieres["fin_possible"],
        calculer_poids_journaliers(),
    )

    # Tentatives refaites : 1 h minimum + délai aléatoire (loi exponentielle).
    toutes = [premieres]
    precedentes = premieres
    for rang in range(2, NB_TENTATIVES_MAX_PAR_QUIZ + 1):
        refaites = precedentes[rng.random(len(precedentes)) < PROBA_REFAIRE].copy()
        delai_sec = 3600 + rng.exponential(
            DELAI_MOYEN_AVANT_REFAIRE_JOURS * 86400, len(refaites)
        )
        refaites["date_debut"] += pd.to_timedelta(delai_sec.round(), unit="s")
        refaites["rang"] = rang
        refaites = refaites[refaites["date_debut"] < refaites["fin_possible"]]
        toutes.append(refaites)
        precedentes = refaites

    return (
        pd.concat(toutes)
        .sort_values("date_debut")
        .reset_index(drop=True)[["utilisateur_id", "contenu_id", "date_debut", "rang"]]
    )


def generer_tentatives_et_reponses(
    rng: np.random.Generator,
    utilisateurs: pd.DataFrame,
    contenus: pd.DataFrame,
    questions: pd.DataFrame,
    themes: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Génère les tables `tentative` et `reponse` (données propres, sans défauts)."""
    planning = planifier_tentatives(rng, utilisateurs, contenus)
    return simuler_tentatives(rng, planning, utilisateurs, contenus, questions, themes)


def simuler_tentatives(
    rng: np.random.Generator,
    planning: pd.DataFrame,
    utilisateurs: pd.DataFrame,
    contenus: pd.DataFrame,
    questions: pd.DataFrame,
    themes: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simule le déroulement de tentatives planifiées et renvoie (tentatives, réponses).

    `planning` : une ligne par tentative (utilisateur_id, contenu_id, date_debut, rang).
    Pour chaque tentative :
    1. est-elle « éclair » (réponses au hasard, < 60 s) ? abandonnée (plus probable
       si le quiz est long) ? Si abandon : seules les premières questions ont une réponse.
    2. chaque réponse est correcte avec une probabilité qui dépend de l'étudiant,
       du thème, de la formation, du rang de la tentative et de la question ;
    3. le `score` est **calculé à partir des réponses** (100 × correctes / nb de
       questions du quiz) : il est cohérent par construction ; `date_fin` et `score`
       restent vides en cas d'abandon.
    Les `id` (tentatives et réponses) commencent à 1.
    """
    tentatives = planning.reset_index(drop=True).copy()
    nb = len(tentatives)

    # Questions triées par quiz puis par ordre : celles d'un quiz sont contiguës.
    questions_triees = questions.sort_values(["contenu_id", "ordre"]).reset_index(
        drop=True
    )
    premiere_ligne = questions_triees.reset_index().groupby("contenu_id")["index"].min()
    nb_questions_quiz = questions_triees.groupby("contenu_id").size()
    nb_questions = tentatives["contenu_id"].map(nb_questions_quiz).to_numpy()

    # 1. Type de tentative : éclair, abandonnée ou terminée normalement.
    est_eclair = rng.random(nb) < PART_TENTATIVES_ECLAIR
    proba_abandon = logistique(
        LOGIT_ABANDON_BASE
        + HAUSSE_LOGIT_ABANDON_PAR_QUESTION * (nb_questions - NB_QUESTIONS_MIN)
    )
    est_abandon = ~est_eclair & (rng.random(nb) < proba_abandon)
    nb_repondues = np.where(est_abandon, rng.integers(0, nb_questions), nb_questions)

    # 2. Une ligne par réponse : i_tentative = la tentative, position = n° de question.
    i_tentative = np.repeat(np.arange(nb), nb_repondues)
    debut_bloc = np.repeat(np.cumsum(nb_repondues) - nb_repondues, nb_repondues)
    position = np.arange(len(i_tentative)) - debut_bloc
    ligne_question = (
        tentatives["contenu_id"].map(premiere_ligne).to_numpy()[i_tentative] + position
    )

    infos_etudiants = utilisateurs.set_index("id")
    niveau = pd.Series(
        rng.normal(0, ECART_TYPE_NIVEAU_ETUDIANT, len(infos_etudiants)),
        index=infos_etudiants.index,
    )
    est_but = infos_etudiants["formation"] == FORMATIONS[1]
    theme_du_quiz = contenus.set_index("id")["theme_id"].map(
        themes.set_index("id")["libelle"]
    )
    libelle_theme = tentatives["contenu_id"].map(theme_du_quiz)

    logit_tentative = (
        LOGIT_BASE
        + tentatives["utilisateur_id"].map(niveau).to_numpy()
        + libelle_theme.map(EFFET_THEME).to_numpy()
        + libelle_theme.map(EFFET_BUT_PAR_THEME).fillna(0).to_numpy()
        * tentatives["utilisateur_id"].map(est_but).to_numpy()
        + BONUS_PAR_TENTATIVE_REFAITE * (tentatives["rang"].to_numpy() - 1)
    )
    logit_reponse = (
        logit_tentative[i_tentative]
        + questions_triees["difficulte_simulee"].to_numpy()[ligne_question]
    )
    proba_correcte = np.where(
        est_eclair[i_tentative], PROBA_HASARD, logistique(logit_reponse)
    )
    est_correcte = rng.random(len(i_tentative)) < proba_correcte

    # Durée de chaque réponse : ~35 s (loi log-normale), 1 à 3 s si tentative éclair.
    duree_sec = np.where(
        est_eclair[i_tentative],
        rng.uniform(1, 2.9, len(i_tentative)),
        rng.lognormal(np.log(DUREE_MEDIANE_PAR_QUESTION_SEC), 0.5, len(i_tentative)),
    )
    temps_ecoule = pd.Series(duree_sec).groupby(i_tentative).cumsum().to_numpy()
    date_reponse = tentatives["date_debut"].to_numpy()[i_tentative] + pd.to_timedelta(
        temps_ecoule.round(), unit="s"
    )

    reponses = pd.DataFrame(
        {
            "est_correcte": est_correcte,
            "date_reponse": date_reponse,
            "tentative_id": i_tentative + 1,
            "question_id": questions_triees["id"].to_numpy()[ligne_question],
        }
    )
    reponses.insert(0, "id", np.arange(1, len(reponses) + 1))

    # 3. Score et date de fin (vides si abandon).
    nb_correctes = np.bincount(i_tentative, weights=est_correcte, minlength=nb)
    derniere_reponse = reponses.groupby("tentative_id")["date_reponse"].max()
    tentatives.insert(0, "id", np.arange(1, nb + 1))
    tentatives["date_fin"] = (
        tentatives["id"].map(derniere_reponse) + pd.Timedelta(seconds=5)
    ).where(~est_abandon)
    tentatives["score"] = pd.Series((100 * nb_correctes / nb_questions).round(1)).where(
        ~est_abandon
    )

    colonnes_mld = [
        "id",
        "date_debut",
        "date_fin",
        "score",
        "utilisateur_id",
        "contenu_id",
    ]
    return tentatives[colonnes_mld], reponses


# =========================================================================================
# Sous-étape 5 : injection des défauts de qualité
# =========================================================================================
# Les défauts sont ajoutés APRÈS la génération propre, chacun par une fonction dédiée.
# L'analyse ne doit pas s'appuyer sur cette liste : elle doit les retrouver par des
# contrôles génériques (complétude, unicité, validité, cohérence, couverture temporelle).


def ajouter_lignes(
    tentatives: pd.DataFrame,
    reponses: pd.DataFrame,
    nouvelles_tentatives: pd.DataFrame,
    nouvelles_reponses: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ajoute des tentatives (et leurs réponses) numérotées à partir de 1, à la suite.

    Les `id` sont décalés après le plus grand `id` existant, comme une clé
    auto-incrémentée : les lignes ajoutées ont les `id` les plus grands.
    """
    decalage_t = tentatives["id"].max()
    decalage_r = reponses["id"].max()
    nouvelles_tentatives = nouvelles_tentatives.assign(
        id=nouvelles_tentatives["id"] + decalage_t
    )
    nouvelles_reponses = nouvelles_reponses.assign(
        id=nouvelles_reponses["id"] + decalage_r,
        tentative_id=nouvelles_reponses["tentative_id"] + decalage_t,
    )
    return (
        pd.concat([tentatives, nouvelles_tentatives], ignore_index=True),
        pd.concat([reponses, nouvelles_reponses], ignore_index=True),
    )


def simuler_panne(
    tentatives: pd.DataFrame, reponses: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Couverture temporelle : aucune donnée pendant SEMAINE_PANNE (panne simulée).

    Rien n'a été enregistré pendant la panne : on retire ces tentatives et on
    renumérote les `id` (en base, il n'y aurait pas de « trou » dans les identifiants).
    """
    debut = pd.Timestamp(SEMAINE_PANNE[0])
    fin = pd.Timestamp(SEMAINE_PANNE[1]) + pd.Timedelta(days=1)
    en_panne = tentatives["date_debut"].between(debut, fin, inclusive="left")
    gardees = tentatives[~en_panne].reset_index(drop=True)
    reponses = reponses[reponses["tentative_id"].isin(gardees["id"])].reset_index(
        drop=True
    )
    nouvel_id = pd.Series(np.arange(1, len(gardees) + 1), index=gardees["id"])
    reponses["tentative_id"] = reponses["tentative_id"].map(nouvel_id)
    reponses["id"] = np.arange(1, len(reponses) + 1)
    gardees["id"] = nouvel_id.to_numpy()
    return gardees, reponses


def ajouter_tentatives_hors_perimetre(
    rng: np.random.Generator,
    tentatives: pd.DataFrame,
    reponses: pd.DataFrame,
    utilisateurs: pd.DataFrame,
    contenus: pd.DataFrame,
    questions: pd.DataFrame,
    themes: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cohérence : tentatives d'enseignants et tentatives sur des quiz non publiés.

    - Des enseignants testent des quiz publiés (ce ne sont pas des étudiants).
    - Des auteurs testent leurs propres quiz en brouillon ou soumis.
    """
    ids_enseignants = utilisateurs.loc[
        utilisateurs["role"] == "enseignant", "id"
    ].to_numpy()
    est_quiz = contenus["type"] == "quiz"
    quiz_publies = contenus[est_quiz & (contenus["statut"] == "publie")]
    quiz_non_publies = contenus[est_quiz & (contenus["statut"] != "publie")]

    nb_ens = NB_DEFAUTS["tentatives_enseignants"]
    nb_np = NB_DEFAUTS["tentatives_quiz_non_publies"]
    lignes_np = rng.choice(len(quiz_non_publies), nb_np)
    planning = pd.DataFrame(
        {
            "utilisateur_id": np.concatenate(
                [
                    rng.choice(ids_enseignants, nb_ens),
                    quiz_non_publies["auteur_id"].to_numpy()[lignes_np],
                ]
            ),
            "contenu_id": np.concatenate(
                [
                    rng.choice(quiz_publies["id"].to_numpy(), nb_ens),
                    quiz_non_publies["id"].to_numpy()[lignes_np],
                ]
            ),
            # Après la création de tous les contenus d'enseignants, avant la fin.
            "date_debut": tirer_dates(
                rng,
                CREATION_CONTENUS_ENSEIGNANTS[1],
                FIN_PERIODE - pd.Timedelta(days=1),
                nb_ens + nb_np,
            ),
            "rang": 1,
        }
    )
    nouvelles_t, nouvelles_r = simuler_tentatives(
        rng, planning, utilisateurs, contenus, questions, themes
    )
    return ajouter_lignes(tentatives, reponses, nouvelles_t, nouvelles_r)


def dupliquer_tentatives(
    rng: np.random.Generator, tentatives: pd.DataFrame, reponses: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Unicité : doubles soumissions (même utilisateur, même quiz, même date à 1 s près).

    La copie a un nouvel `id` ; ses réponses sont copiées elles aussi.
    """
    terminees = tentatives.index[tentatives["date_fin"].notna()]
    lignes = rng.choice(terminees, NB_DEFAUTS["tentatives_en_double"], replace=False)
    copies = tentatives.loc[lignes].copy()
    decalage = pd.to_timedelta(rng.integers(0, 2, len(copies)), unit="s")  # 0 ou 1 s
    copies["date_debut"] += decalage
    copies["date_fin"] += decalage

    ancien_vers_nouveau = pd.Series(
        np.arange(1, len(copies) + 1), index=copies["id"].to_numpy()
    )
    decalage_par_ancien_id = pd.Series(decalage, index=copies["id"].to_numpy())
    reponses_copiees = reponses[reponses["tentative_id"].isin(copies["id"])].copy()
    reponses_copiees["date_reponse"] += reponses_copiees["tentative_id"].map(
        decalage_par_ancien_id
    )
    reponses_copiees["tentative_id"] = reponses_copiees["tentative_id"].map(
        ancien_vers_nouveau
    )
    reponses_copiees["id"] = np.arange(1, len(reponses_copiees) + 1)
    copies["id"] = ancien_vers_nouveau.to_numpy()
    return ajouter_lignes(tentatives, reponses, copies, reponses_copiees)


def dupliquer_reponses(
    rng: np.random.Generator, reponses: pd.DataFrame
) -> pd.DataFrame:
    """Unicité : réponses enregistrées deux fois (même tentative, même question)."""
    lignes = rng.choice(len(reponses), NB_DEFAUTS["reponses_en_double"], replace=False)
    copies = reponses.iloc[lignes].copy()
    copies["date_reponse"] += pd.Timedelta(seconds=1)
    copies["id"] = np.arange(
        reponses["id"].max() + 1, reponses["id"].max() + len(copies) + 1
    )
    return pd.concat([reponses, copies], ignore_index=True)


def corrompre_tentatives(
    rng: np.random.Generator,
    tentatives: pd.DataFrame,
    reponses: pd.DataFrame,
    utilisateurs: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Modifie des valeurs de tentatives terminées d'étudiants (une tentative = un défaut).

    - Complétude : `score` manquant alors que `date_fin` est renseignée.
    - Validité : `score` > 100 (score enregistré ×10) ; `date_fin` < `date_debut`
      (dates inversées) ; durée > 3 h (onglet resté ouvert : valeur **réelle**).
    - Cohérence : `score` stocké ≠ score recalculé depuis les réponses.
    - Couverture temporelle : dates hors période (1970 = date « zéro » d'un bug,
      ou un an trop tôt) ; tentatives antérieures à l'inscription de l'étudiant.
    """
    tentatives = tentatives.copy()
    reponses = reponses.copy()
    date_inscription = tentatives["utilisateur_id"].map(
        utilisateurs.set_index("id")["date_inscription"]
    )
    role = tentatives["utilisateur_id"].map(utilisateurs.set_index("id")["role"])
    eligibles = tentatives.index[
        tentatives["date_fin"].notna() & (role == "etudiant")
    ].to_numpy()
    # Chaque tentative ne reçoit qu'un seul défaut : on pioche sans remise.
    reserve = list(rng.permutation(eligibles))

    def piocher(nb: int, condition: pd.Series | None = None) -> list[int]:
        choisies = [i for i in reserve if condition is None or condition[i]][:nb]
        for i in choisies:
            reserve.remove(i)
        return choisies

    def decaler(lignes: list[int], decalage: pd.Series, avec_reponses: bool) -> None:
        """Décale date_debut et date_fin (et, si demandé, les réponses) de `decalage`."""
        for colonne in ["date_debut", "date_fin"]:
            tentatives.loc[lignes, colonne] += decalage.to_numpy()
        if avec_reponses:
            par_tentative = pd.Series(
                decalage.to_numpy(), index=tentatives.loc[lignes, "id"].to_numpy()
            )
            concernees = reponses["tentative_id"].isin(par_tentative.index)
            reponses.loc[concernees, "date_reponse"] += (
                reponses.loc[concernees, "tentative_id"].map(par_tentative).to_numpy()
            )

    # Tentatives antérieures à l'inscription : étudiants inscrits après début octobre ;
    # toute la tentative (et ses réponses) est avancée de 1 à 20 jours avant l'inscription.
    lignes = piocher(
        NB_DEFAUTS["tentatives_avant_inscription"],
        date_inscription > DEBUT_PERIODE + pd.Timedelta(days=30),
    )
    jours_avant = pd.to_timedelta(rng.integers(1, 20, len(lignes)), unit="D")
    recul = (
        tentatives.loc[lignes, "date_debut"] - date_inscription[lignes] + jours_avant
    )
    decaler(lignes, -recul, avec_reponses=True)

    lignes = piocher(NB_DEFAUTS["tentatives_score_manquant"])
    tentatives.loc[lignes, "score"] = np.nan

    # Score enregistré ×10 (erreur d'unité), au moins 105.
    lignes = piocher(NB_DEFAUTS["tentatives_score_sup_100"])
    tentatives.loc[lignes, "score"] = (tentatives.loc[lignes, "score"] * 10).clip(
        lower=105
    )

    lignes = piocher(NB_DEFAUTS["tentatives_fin_avant_debut"])
    tentatives.loc[lignes, ["date_debut", "date_fin"]] = tentatives.loc[
        lignes, ["date_fin", "date_debut"]
    ].to_numpy()

    # Onglet resté ouvert : la dernière réponse et la fin arrivent 3 à 30 h plus tard.
    lignes = piocher(NB_DEFAUTS["tentatives_duree_sup_3h"])
    attente = pd.Series(
        pd.to_timedelta(rng.integers(3 * 3600, 30 * 3600, len(lignes)), unit="s"),
        index=tentatives.loc[lignes, "id"].to_numpy(),
    )
    tentatives.loc[lignes, "date_fin"] += attente.to_numpy()
    derniere_reponse = (
        reponses[reponses["tentative_id"].isin(attente.index)]
        .groupby("tentative_id")["date_reponse"]
        .idxmax()
    )
    reponses.loc[derniere_reponse.to_numpy(), "date_reponse"] += attente[
        derniere_reponse.index
    ].to_numpy()

    # Score stocké modifié de 5 à 25 points (vers le centre, pour rester entre 0 et 100).
    lignes = piocher(NB_DEFAUTS["tentatives_score_incoherent"])
    score = tentatives.loc[lignes, "score"]
    ecart = rng.uniform(5, 25, len(lignes))
    tentatives.loc[lignes, "score"] = (
        score.where(score <= 50, score - ecart).where(score > 50, score + ecart)
    ).round(1)

    # Hors période : moitié au 1er janvier 1970 (date « zéro » d'un bug),
    # moitié un an trop tôt. Les réponses, elles, gardent leurs vraies dates.
    nb_hors_periode = NB_DEFAUTS["tentatives_hors_periode"]
    lignes = piocher(nb_hors_periode)
    vers_1970, un_an_avant = (
        lignes[: nb_hors_periode // 2],
        lignes[nb_hors_periode // 2 :],
    )
    decaler(
        vers_1970,
        pd.Timestamp("1970-01-01")
        - tentatives.loc[vers_1970, "date_debut"].dt.normalize(),
        avec_reponses=False,
    )
    decaler(
        un_an_avant,
        pd.Series(pd.Timedelta(days=-365), index=un_an_avant),
        avec_reponses=False,
    )

    return tentatives, reponses


def corrompre_formations(
    rng: np.random.Generator, utilisateurs: pd.DataFrame
) -> pd.DataFrame:
    """Complétude et cohérence de `formation` (étudiants seulement).

    - Quelques étudiants sans formation renseignée.
    - Des variantes d'écriture (abréviations, casse, espaces, accents manquants).
    """
    utilisateurs = utilisateurs.copy()
    etudiants = utilisateurs.index[utilisateurs["role"] == "etudiant"].to_numpy()
    nb_vides = NB_DEFAUTS["etudiants_sans_formation"]
    nb_variantes = NB_DEFAUTS["etudiants_formation_mal_ecrite"]
    lignes = rng.choice(etudiants, nb_vides + nb_variantes, replace=False)

    utilisateurs.loc[lignes[:nb_vides], "formation"] = np.nan
    for i in lignes[nb_vides:]:
        variantes = VARIANTES_FORMATION[str(utilisateurs.at[i, "formation"])]
        utilisateurs.at[i, "formation"] = variantes[rng.integers(len(variantes))]
    return utilisateurs


def injecter_defauts(
    rng: np.random.Generator,
    utilisateurs: pd.DataFrame,
    contenus: pd.DataFrame,
    questions: pd.DataFrame,
    themes: pd.DataFrame,
    tentatives: pd.DataFrame,
    reponses: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Injecte tous les défauts de qualité ; renvoie (utilisateurs, tentatives, réponses).

    Les tables reçues ne sont pas modifiées (on travaille sur des copies).
    Ordre : d'abord les ajouts de lignes, puis la panne (pour qu'aucune ligne ajoutée
    ne tombe pendant la panne), puis les valeurs modifiées.
    """
    tentatives, reponses = ajouter_tentatives_hors_perimetre(
        rng, tentatives, reponses, utilisateurs, contenus, questions, themes
    )
    tentatives, reponses = dupliquer_tentatives(rng, tentatives, reponses)
    tentatives, reponses = simuler_panne(tentatives, reponses)
    reponses = dupliquer_reponses(rng, reponses)
    tentatives, reponses = corrompre_tentatives(rng, tentatives, reponses, utilisateurs)
    utilisateurs = corrompre_formations(rng, utilisateurs)
    return utilisateurs, tentatives, reponses


# =========================================================================================
# Sous-étape 6 : écriture des CSV
# =========================================================================================


def ecrire_csv(
    tables: dict[str, pd.DataFrame], dossier: Path = DOSSIER_SORTIE
) -> pd.DataFrame:
    """Écrit un CSV par table (`<nom_table>.csv`) avec **seulement les colonnes du MLD**.

    - Les colonnes de travail (ex. `difficulte_simulee`) ne sont jamais exportées.
    - Dates au format ISO `AAAA-MM-JJ HH:MM:SS` ; valeurs manquantes = champ vide ;
      encodage UTF-8 (accents) ; pas d'index pandas.
    Lève `KeyError` si une table attendue manque ou n'a pas toutes ses colonnes.
    Renvoie un résumé : nombre de lignes, de colonnes et taille de chaque fichier.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    resume = []
    for nom_table, colonnes in COLONNES_MLD.items():
        chemin = dossier / f"{nom_table}.csv"
        tables[nom_table][colonnes].to_csv(
            chemin, index=False, encoding="utf-8", date_format="%Y-%m-%d %H:%M:%S"
        )
        resume.append(
            {
                "fichier": chemin.name,
                "lignes": len(tables[nom_table]),
                "colonnes": len(colonnes),
                "taille_ko": round(chemin.stat().st_size / 1024, 1),
            }
        )
    return pd.DataFrame(resume).set_index("fichier")


def main() -> None:
    """Génère les 7 tables et les écrit en CSV dans data/brut/ (lancement hors notebook)."""
    rng, faux = creer_generateurs()
    utilisateurs = generer_utilisateurs(rng, faux)
    consentements = generer_consentements(rng, utilisateurs)
    themes = generer_themes()
    contenus = generer_contenus(rng, utilisateurs, themes)
    questions = generer_questions(rng, contenus, themes)
    tentatives, reponses = generer_tentatives_et_reponses(
        rng, utilisateurs, contenus, questions, themes
    )
    utilisateurs_export, tentatives_export, reponses_export = injecter_defauts(
        rng, utilisateurs, contenus, questions, themes, tentatives, reponses
    )
    resume = ecrire_csv(
        {
            "utilisateur": utilisateurs_export,
            "consentement": consentements,
            "theme": themes,
            "contenu": contenus,
            "question": questions,
            "tentative": tentatives_export,
            "reponse": reponses_export,
        }
    )
    print(resume.to_string())


if __name__ == "__main__":
    main()
