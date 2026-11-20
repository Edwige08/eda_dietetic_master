"""Chargement (et, plus tard, nettoyage) de l'export Dietetic Master.

Ces fonctions sont appelées par le notebook `eda_tentatives.ipynb` et testées par
`tests/test_nettoyage.py`. Elles ne dépendent pas du générateur : elles doivent
fonctionner de la même façon sur un vrai export de la base.
"""

from pathlib import Path

import pandas as pd

DOSSIER_BRUT = Path(__file__).resolve().parent.parent / "data" / "brut"

# Schéma attendu : pour chaque table, ses colonnes et le type voulu après chargement.
# - "id"      : identifiant → texte (jamais de calcul dessus, mêmes types dans les jointures)
# - "date"    : date-heure
# - "booleen" : vrai / faux (avec valeurs manquantes possibles)
# - "decimal" : nombre à virgule ; "entier" : nombre entier
# - "texte"   : chaîne de caractères
SCHEMA: dict[str, dict[str, str]] = {
    "utilisateur": {
        "id": "id",
        "email": "texte",
        "nom": "texte",
        "prenom": "texte",
        "role": "texte",
        "formation": "texte",
        "date_inscription": "date",
        "is_active": "booleen",
    },
    "consentement": {
        "id": "id",
        "utilisateur_id": "id",
        "finalite": "texte",
        "accorde": "booleen",
        "date_choix": "date",
    },
    "theme": {"id": "id", "libelle": "texte"},
    "contenu": {
        "id": "id",
        "type": "texte",
        "titre": "texte",
        "statut": "texte",
        "est_contenu_de_base": "booleen",
        "date_creation": "date",
        "auteur_id": "id",
        "theme_id": "id",
        "version_de_id": "id",
    },
    "question": {"id": "id", "enonce": "texte", "ordre": "entier", "contenu_id": "id"},
    "tentative": {
        "id": "id",
        "date_debut": "date",
        "date_fin": "date",
        "score": "decimal",
        "utilisateur_id": "id",
        "contenu_id": "id",
    },
    "reponse": {
        "id": "id",
        "est_correcte": "booleen",
        "date_reponse": "date",
        "tentative_id": "id",
        "question_id": "id",
    },
}

# Identifiants directs : inutiles à l'analyse → supprimés dès le chargement (RGPD).
COLONNES_IDENTITE = ["email", "nom", "prenom"]

VALEURS_BOOLEENNES = {
    "true": True,
    "t": True,
    "1": True,
    "false": False,
    "f": False,
    "0": False,
}


class ErreurDonnees(ValueError):
    """L'export est incomplet ou ne respecte pas le schéma attendu."""


def convertir_colonne(serie: pd.Series, type_voulu: str) -> pd.Series:
    """Convertit une colonne lue en texte vers son type voulu.

    Les valeurs impossibles à convertir deviennent manquantes (`errors="coerce"`) :
    c'est à l'appelant de les **compter** (voir `charger`).
    """
    if type_voulu == "date":
        return pd.to_datetime(serie, format="ISO8601", errors="coerce")
    if type_voulu == "decimal":
        return pd.to_numeric(serie, errors="coerce")
    if type_voulu == "entier":
        return pd.to_numeric(serie, errors="coerce").astype("Int64")
    if type_voulu == "booleen":
        return serie.str.strip().str.lower().map(VALEURS_BOOLEENNES).astype("boolean")
    return serie.astype("string")  # "id" et "texte" restent du texte


def charger(
    dossier: Path = DOSSIER_BRUT,
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Charge les 7 CSV de l'export, avec les bons types.

    1. Tout est lu **en texte** (`dtype="string"`) : pandas ne devine rien
       (un identifiant `007` ou une date mal écrite ne sont pas transformés en silence).
    2. Chaque colonne est convertie explicitement selon `SCHEMA`.
    3. Les colonnes d'identité (email, nom, prénom) sont supprimées (RGPD).

    Renvoie `(tables, rapport)` :
    - `tables` : un DataFrame par table ;
    - `rapport` : pour chaque colonne convertie, le nombre de valeurs non vides
      **perdues** par la conversion (valeurs invalides devenues NaN / NaT).

    Lève `ErreurDonnees` si un fichier ou une colonne attendue manque.
    """
    tables: dict[str, pd.DataFrame] = {}
    lignes_rapport = []
    for nom_table, colonnes in SCHEMA.items():
        chemin = dossier / f"{nom_table}.csv"
        if not chemin.exists():
            raise ErreurDonnees(f"Fichier manquant : {chemin}")
        brut = pd.read_csv(chemin, dtype="string")

        manquantes = sorted(set(colonnes) - set(brut.columns))
        if manquantes:
            raise ErreurDonnees(f"{chemin.name} : colonnes manquantes {manquantes}")

        table = pd.DataFrame(index=brut.index)
        for colonne, type_voulu in colonnes.items():
            table[colonne] = convertir_colonne(brut[colonne], type_voulu)
            if type_voulu not in ("id", "texte"):
                lignes_rapport.append(
                    {
                        "table": nom_table,
                        "colonne": colonne,
                        "type": type_voulu,
                        "vides_dans_le_csv": int(brut[colonne].isna().sum()),
                        "perdues_a_la_conversion": int(
                            table[colonne].isna().sum() - brut[colonne].isna().sum()
                        ),
                    }
                )
        tables[nom_table] = table.drop(
            columns=[c for c in COLONNES_IDENTITE if c in table.columns]
        )

    rapport = pd.DataFrame(lignes_rapport).set_index(["table", "colonne"])
    return tables, rapport


# ---------------------------------------------------------------------------
# Nettoyage : application des décisions du journal (étape 2 du notebook)
# ---------------------------------------------------------------------------

# Période et seuils, justifiés dans le notebook (contrôles 2.2 à 2.5).
DEBUT_ANNEE = pd.Timestamp("2026-09-01")
FIN_ANNEE = pd.Timestamp("2027-06-30 23:59:59")
DATE_EXPORT = pd.Timestamp("2027-07-01")
SEUIL_DOUBLE_SOUMISSION = pd.Timedelta(seconds=60)
SEUIL_DUREE_SUSPECTE = pd.Timedelta(hours=3)
SEUIL_TENTATIVE_ECLAIR = pd.Timedelta(seconds=60)  # rupture nette 60-90 s (3.2)
DELAI_EN_COURS = pd.Timedelta(hours=24)
TOLERANCE_ARRONDI = 0.1  # points de score (score stocké avec une décimale)

CLE_REPONSE = ["tentative_id", "question_id"]
CLE_TENTATIVE = ["utilisateur_id", "contenu_id"]


def normaliser_formation(formation: pd.Series) -> pd.Series:
    """Ramène les écritures de la formation à « BTS », « BUT » ou « inconnue ».

    Classement par le début du libellé (« bts… », « but… »), après suppression des
    espaces et des majuscules : couvre les accents manquants et les abréviations
    sans liste de correspondances à tenir à jour.
    """
    minuscule = formation.str.strip().str.lower()
    resultat = pd.Series("inconnue", index=formation.index, dtype="string")
    resultat[minuscule.str.startswith("bts").fillna(False)] = "BTS"
    resultat[minuscule.str.startswith("but").fillna(False)] = "BUT"
    return resultat


def dates_des_reponses(reponse: pd.DataFrame) -> pd.DataFrame:
    """Date de la première et de la dernière réponse de chaque tentative."""
    dates = reponse.groupby("tentative_id")["date_reponse"]
    return pd.DataFrame(
        {"premiere_reponse": dates.min(), "derniere_reponse": dates.max()}
    )


def echanger_dates_inversees(
    tentative: pd.DataFrame, reponse: pd.DataFrame
) -> tuple[pd.DataFrame, int]:
    """Échange date_debut et date_fin quand elles sont inversées.

    L'inversion n'est corrigée que si elle est **prouvée** : les réponses de la
    tentative se situent entre date_fin et date_debut.
    """
    tentative = tentative.copy()
    dates = tentative[["id"]].join(dates_des_reponses(reponse), on="id")
    inversee = (
        (tentative["date_fin"] < tentative["date_debut"])
        & (dates["premiere_reponse"] >= tentative["date_fin"])
        & (dates["derniere_reponse"] <= tentative["date_debut"])
    ).fillna(False)
    debut = tentative.loc[inversee, "date_debut"].copy()
    tentative.loc[inversee, "date_debut"] = tentative.loc[inversee, "date_fin"]
    tentative.loc[inversee, "date_fin"] = debut
    tentative.loc[inversee, "date_corrigee"] = True
    return tentative, int(inversee.sum())


def recaler_dates_hors_periode(
    tentative: pd.DataFrame, reponse: pd.DataFrame
) -> tuple[pd.DataFrame, int]:
    """Décale d'un nombre entier de jours les tentatives datées hors période.

    Correction possible seulement si les réponses sont, elles, dans la période :
    l'heure de la tentative est juste, seule la date est fausse (ex. 1970-01-01).
    """
    tentative = tentative.copy()
    premiere = tentative[["id"]].join(dates_des_reponses(reponse), on="id")[
        "premiere_reponse"
    ]
    hors_periode = ~tentative["date_debut"].between(DEBUT_ANNEE, FIN_ANNEE)
    corrigeable = (hors_periode & premiere.between(DEBUT_ANNEE, FIN_ANNEE)).fillna(
        False
    )
    decalage = (premiere - tentative["date_debut"]).dt.floor("D")
    tentative.loc[corrigeable, "date_debut"] += decalage[corrigeable]
    tentative.loc[corrigeable, "date_fin"] += decalage[corrigeable]
    tentative.loc[corrigeable, "date_corrigee"] = True
    return tentative, int(corrigeable.sum())


def reperer_tentatives_en_double(tentative: pd.DataFrame) -> pd.Series:
    """Identifiants des tentatives en double (double soumission).

    Même utilisateur, même contenu, début moins de `SEUIL_DOUBLE_SOUMISSION` après la
    tentative précédente. On garde la première (à date égale : la première du fichier).
    """
    triees = tentative.sort_values([*CLE_TENTATIVE, "date_debut"], kind="stable")
    ecart = triees.groupby(CLE_TENTATIVE)["date_debut"].diff()
    return triees.loc[ecart < SEUIL_DOUBLE_SOUMISSION, "id"]


def calculer_scores(
    tentative: pd.DataFrame, reponse: pd.DataFrame, question: pd.DataFrame
) -> pd.DataFrame:
    """Ajoute le score recalculé depuis les réponses et les drapeaux de score.

    score_recalcule = 100 × réponses correctes / nombre de questions du quiz
    (tentatives terminées seulement). C'est le score utilisé pour l'analyse.
    """
    tentative = tentative.copy()
    nb_questions = question.groupby("contenu_id").size()
    nb_correctes = reponse.groupby("tentative_id")["est_correcte"].sum()
    terminee = tentative["date_fin"].notna()

    recalcule = (
        100
        * tentative["id"].map(nb_correctes).fillna(0)
        / tentative["contenu_id"].map(nb_questions)
    ).astype("Float64")
    tentative["score_recalcule"] = recalcule.where(terminee)

    score = tentative["score"]
    tentative["score_manquant"] = terminee & score.isna()
    tentative["score_invalide"] = (~score.between(0, 100)).fillna(False)
    ecart = (score - tentative["score_recalcule"]).abs()
    tentative["score_incoherent"] = (ecart > TOLERANCE_ARRONDI).fillna(
        False
    ) & ~tentative["score_invalide"]
    return tentative


def nettoyer(
    tables: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Applique les décisions du journal de décisions, dans l'ordre.

    Les tables reçues ne sont **pas modifiées** (on travaille sur des copies).
    L'ordre compte, car les défauts se cumulent :
    1. réponses en double supprimées (sinon elles faussent le score recalculé) ;
    2. dates inversées échangées, puis dates hors période recalées
       (avant la recherche des doublons, qui compare les dates de début) ;
    3. tentatives en double supprimées, avec leurs réponses ;
    4. score recalculé et drapeaux de score ;
    5. durée, drapeaux de durée (suspecte, éclair), statut (terminée / abandon /
       en cours) ;
    6. drapeaux d'ordre logique (avant inscription, avant création du quiz) ;
    7. formation normalisée.

    Renvoie `(tables_propres, bilan)` ; `bilan` compte les lignes supprimées,
    corrigées ou signalées à chaque étape.
    """
    propres = {nom: table.copy() for nom, table in tables.items()}
    bilan: list[dict[str, object]] = []

    def tracer(etape: str, table: str, action: str, nb: int) -> None:
        bilan.append({"etape": etape, "table": table, "action": action, "lignes": nb})

    # 1. Réponses en double
    reponse = propres["reponse"]
    en_double = reponse.duplicated(subset=CLE_REPONSE)
    reponse = reponse[~en_double]
    tracer("réponses en double", "reponse", "supprimées", int(en_double.sum()))

    # 2. Dates
    tentative = propres["tentative"].assign(date_corrigee=False)
    tentative, nb = echanger_dates_inversees(tentative, reponse)
    tracer("date_debut et date_fin inversées", "tentative", "corrigées", nb)
    tentative, nb = recaler_dates_hors_periode(tentative, reponse)
    tracer("dates hors période (jours entiers)", "tentative", "corrigées", nb)

    # 3. Tentatives en double, et leurs réponses
    ids_doubles = reperer_tentatives_en_double(tentative)
    tentative = tentative[~tentative["id"].isin(ids_doubles)]
    reponses_des_doubles = reponse["tentative_id"].isin(ids_doubles)
    reponse = reponse[~reponses_des_doubles]
    tracer("tentatives en double", "tentative", "supprimées", len(ids_doubles))
    tracer(
        "réponses des tentatives en double",
        "reponse",
        "supprimées",
        int(reponses_des_doubles.sum()),
    )

    # 4. Scores
    tentative = calculer_scores(tentative, reponse, propres["question"])
    for drapeau in ("score_manquant", "score_invalide", "score_incoherent"):
        tracer(
            f"{drapeau} (score recalculé utilisé)",
            "tentative",
            "signalées",
            int(tentative[drapeau].sum()),
        )

    # 5. Durée et statut
    tentative["duree_sec"] = (
        tentative["date_fin"] - tentative["date_debut"]
    ).dt.total_seconds()
    tentative["duree_suspecte"] = (
        tentative["duree_sec"] > SEUIL_DUREE_SUSPECTE.total_seconds()
    ).fillna(False)
    tracer(
        "durée > 3 h", "tentative", "signalées", int(tentative["duree_suspecte"].sum())
    )
    tentative["tentative_eclair"] = (
        tentative["duree_sec"] < SEUIL_TENTATIVE_ECLAIR.total_seconds()
    ).fillna(False)
    tracer(
        "tentatives éclair (< 60 s)",
        "tentative",
        "signalées",
        int(tentative["tentative_eclair"].sum()),
    )
    en_cours = tentative["date_fin"].isna() & (
        tentative["date_debut"] > DATE_EXPORT - DELAI_EN_COURS
    )
    tentative["statut_tentative"] = pd.Series(
        "terminee", index=tentative.index, dtype="string"
    )
    tentative.loc[tentative["date_fin"].isna(), "statut_tentative"] = "abandon"
    tentative.loc[en_cours, "statut_tentative"] = "en_cours"
    tracer(
        "tentatives en cours à l'export", "tentative", "signalées", int(en_cours.sum())
    )

    # 6. Ordre logique des dates
    utilisateur = propres["utilisateur"]
    contenu = propres["contenu"]
    inscription = tentative["utilisateur_id"].map(
        utilisateur.set_index("id")["date_inscription"]
    )
    creation = tentative["contenu_id"].map(contenu.set_index("id")["date_creation"])
    tentative["avant_inscription"] = (tentative["date_debut"] < inscription).fillna(
        False
    )
    tentative["avant_creation"] = (tentative["date_debut"] < creation).fillna(False)
    for drapeau in ("avant_inscription", "avant_creation"):
        tracer(drapeau, "tentative", "signalées", int(tentative[drapeau].sum()))

    # 7. Formation
    utilisateur = utilisateur.copy()
    utilisateur["formation_normalisee"] = normaliser_formation(
        utilisateur["formation"]
    ).where(utilisateur["role"] == "etudiant")
    tracer(
        "étudiants sans formation (« inconnue »)",
        "utilisateur",
        "signalées",
        int((utilisateur["formation_normalisee"] == "inconnue").sum()),
    )

    propres["tentative"] = tentative.reset_index(drop=True)
    propres["reponse"] = reponse.reset_index(drop=True)
    propres["utilisateur"] = utilisateur
    return propres, pd.DataFrame(bilan)


# ---------------------------------------------------------------------------
# Périmètre de l'analyse (étape 3 du notebook)
# ---------------------------------------------------------------------------

FINALITE_ANALYSE = "analyse_resultats"


def dernier_consentement(consentement: pd.DataFrame) -> pd.Series:
    """Dernier choix en date de chaque utilisateur pour la finalité de l'analyse.

    Renvoie une série booléenne indexée par utilisateur_id (True = accord).
    """
    choix = consentement[consentement["finalite"] == FINALITE_ANALYSE]
    derniers = choix.sort_values("date_choix", kind="stable").groupby("utilisateur_id")
    return derniers["accorde"].last()


def appliquer_perimetre(
    tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Restreint l'analyse au périmètre du cadrage et ajoute les variables dérivées.

    Périmètre : tentatives d'étudiants ayant consenti (dernier choix en date),
    sur des quiz publiés. Chaque filtre est compté dans le bilan des exclusions.

    Variables ajoutées : rôle, formation, consentement, type/statut du contenu,
    thème, version_de_id, type_auteur, nb_questions, rang_tentative.

    Renvoie `(tentatives, reponses, bilan)` : les tentatives du périmètre,
    leurs réponses, et le nombre de tentatives et d'étudiants exclus à chaque filtre.
    """
    utilisateur = tables["utilisateur"].set_index("id")
    contenu = tables["contenu"].set_index("id")
    libelle_theme = tables["theme"].set_index("id")["libelle"]
    nb_questions = tables["question"].groupby("contenu_id").size()
    consenti = dernier_consentement(tables["consentement"])

    tentative = tables["tentative"].copy()
    tentative["role"] = tentative["utilisateur_id"].map(utilisateur["role"])
    tentative["formation"] = tentative["utilisateur_id"].map(
        utilisateur["formation_normalisee"]
    )
    tentative["consentement"] = (
        tentative["utilisateur_id"].map(consenti).fillna(False).astype(bool)
    )
    for colonne in ("type", "statut", "version_de_id", "est_contenu_de_base"):
        tentative[colonne] = tentative["contenu_id"].map(contenu[colonne])
    tentative["theme"] = (
        tentative["contenu_id"].map(contenu["theme_id"]).map(libelle_theme)
    )
    role_auteur = contenu["auteur_id"].map(utilisateur["role"])
    tentative["type_auteur"] = (
        tentative["contenu_id"]
        .map(role_auteur.where(~contenu["est_contenu_de_base"], "plateforme"))
        .astype("string")
    )
    tentative["nb_questions"] = tentative["contenu_id"].map(nb_questions)

    filtres = [
        ("rôle étudiant", tentative["role"] == "etudiant"),
        ("contenu de type quiz", tentative["type"] == "quiz"),
        ("quiz publié", tentative["statut"] == "publie"),
        ("consentement accordé (dernier choix)", tentative["consentement"]),
    ]
    bilan: list[dict[str, object]] = []
    garde = pd.Series(True, index=tentative.index)
    for nom, condition in filtres:
        exclues = garde & ~condition.fillna(False)
        bilan.append(
            {
                "filtre": nom,
                "tentatives_exclues": int(exclues.sum()),
                "utilisateurs_exclus": int(
                    tentative.loc[exclues, "utilisateur_id"].nunique()
                ),
                "tentatives_restantes": int((garde & ~exclues).sum()),
            }
        )
        garde = garde & ~exclues

    perimetre = tentative[garde].copy()
    # Rang de la tentative pour un même (étudiant, quiz), par date de début
    perimetre = perimetre.sort_values([*CLE_TENTATIVE, "date_debut"], kind="stable")
    perimetre["rang_tentative"] = perimetre.groupby(CLE_TENTATIVE).cumcount() + 1
    perimetre = perimetre.sort_values("date_debut", kind="stable").reset_index(
        drop=True
    )

    reponse = tables["reponse"]
    reponses_perimetre = reponse[reponse["tentative_id"].isin(perimetre["id"])]
    return (
        perimetre,
        reponses_perimetre.reset_index(drop=True),
        pd.DataFrame(bilan).set_index("filtre"),
    )
