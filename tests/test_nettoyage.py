"""Tests des fonctions de src/nettoyage.py (un assert par test)."""

from pathlib import Path

import pandas as pd
import pytest

from src.nettoyage import (
    COLONNES_IDENTITE,
    SCHEMA,
    ErreurDonnees,
    appliquer_perimetre,
    charger,
    convertir_colonne,
    nettoyer,
)

# Une valeur valide par type, pour fabriquer un export minimal d'une ligne par table.
VALEUR_EXEMPLE = {
    "id": "1",
    "date": "2026-09-01 10:00:00",
    "booleen": "True",
    "decimal": "50.0",
    "entier": "1",
    "texte": "x",
}


def ecrire_export_minimal(dossier: Path) -> None:
    """Écrit les 7 CSV avec une seule ligne valide chacun."""
    for nom_table, colonnes in SCHEMA.items():
        ligne = {
            colonne: [VALEUR_EXEMPLE[type_]] for colonne, type_ in colonnes.items()
        }
        pd.DataFrame(ligne).to_csv(dossier / f"{nom_table}.csv", index=False)


@pytest.fixture
def export_minimal(tmp_path: Path) -> Path:
    """Dossier temporaire contenant un export minimal valide."""
    ecrire_export_minimal(tmp_path)
    return tmp_path


def test_identifiants_lus_comme_texte(export_minimal: Path) -> None:
    tables, _ = charger(export_minimal)
    assert tables["tentative"]["utilisateur_id"].dtype == "string"


def test_dates_converties_en_datetime(export_minimal: Path) -> None:
    tables, _ = charger(export_minimal)
    assert pd.api.types.is_datetime64_any_dtype(tables["tentative"]["date_debut"])


def test_booleens_convertis(export_minimal: Path) -> None:
    tables, _ = charger(export_minimal)
    assert tables["reponse"]["est_correcte"].dtype == "boolean"


def test_colonnes_identite_supprimees(export_minimal: Path) -> None:
    tables, _ = charger(export_minimal)
    assert not {"email", "nom", "prenom"} & set(tables["utilisateur"].columns)


def test_date_invalide_comptee_dans_le_rapport(export_minimal: Path) -> None:
    chemin = export_minimal / "tentative.csv"
    tentative = pd.read_csv(chemin, dtype="string")
    tentative.loc[0, "date_debut"] = "pas une date"
    tentative.to_csv(chemin, index=False)
    _, rapport = charger(export_minimal)
    assert rapport.loc[("tentative", "date_debut"), "perdues_a_la_conversion"] == 1


def test_valeur_vide_non_comptee_comme_perdue(export_minimal: Path) -> None:
    chemin = export_minimal / "tentative.csv"
    tentative = pd.read_csv(chemin, dtype="string")
    tentative.loc[0, "score"] = pd.NA
    tentative.to_csv(chemin, index=False)
    _, rapport = charger(export_minimal)
    assert rapport.loc[("tentative", "score"), "perdues_a_la_conversion"] == 0


def test_fichier_manquant_leve_erreur(export_minimal: Path) -> None:
    (export_minimal / "theme.csv").unlink()
    with pytest.raises(ErreurDonnees):
        charger(export_minimal)


def test_colonne_manquante_leve_erreur(export_minimal: Path) -> None:
    chemin = export_minimal / "reponse.csv"
    pd.read_csv(chemin).drop(columns=["est_correcte"]).to_csv(chemin, index=False)
    with pytest.raises(ErreurDonnees):
        charger(export_minimal)


# ---------------------------------------------------------------------------
# nettoyer() : un mini-export où chaque tentative porte UN défaut
# ---------------------------------------------------------------------------

# Un étudiant, un quiz publié de 2 questions. Tentatives (id → défaut) :
# 1 normale · 2 double soumission de 1 · 3 dates inversées · 4 datée en 1970
# 5 score stocké × 10 · 6 abandon · 7 durée de 5 h · 8 en cours à l'export
TENTATIVES = [
    ("1", "2026-10-01 10:00:00", "2026-10-01 10:05:00", "50.0"),
    ("2", "2026-10-01 10:00:01", "2026-10-01 10:05:01", "50.0"),
    ("3", "2026-11-01 10:10:00", "2026-11-01 10:00:00", "100.0"),
    ("4", "1970-01-01 09:00:00", "1970-01-01 09:05:00", "0.0"),
    ("5", "2027-01-10 10:00:00", "2027-01-10 10:05:00", "500.0"),
    ("6", "2027-02-01 10:00:00", None, None),
    ("7", "2027-03-01 10:00:00", "2027-03-01 15:00:00", "50.0"),
    ("8", "2027-06-30 20:00:00", None, None),
]
# (tentative_id, question_id, est_correcte, date_reponse)
REPONSES = [
    ("1", "1", "True", "2026-10-01 10:01:00"),
    ("1", "1", "True", "2026-10-01 10:01:00"),  # réponse en double
    ("1", "2", "False", "2026-10-01 10:04:00"),
    ("2", "1", "True", "2026-10-01 10:01:01"),
    ("2", "2", "False", "2026-10-01 10:04:01"),
    ("3", "1", "True", "2026-11-01 10:02:00"),
    ("3", "2", "True", "2026-11-01 10:08:00"),
    ("4", "1", "False", "2026-12-01 09:01:00"),
    ("4", "2", "False", "2026-12-01 09:04:00"),
    ("5", "1", "True", "2027-01-10 10:01:00"),
    ("5", "2", "False", "2027-01-10 10:04:00"),
    ("6", "1", "True", "2027-02-01 10:01:00"),
    ("7", "1", "True", "2027-03-01 10:01:00"),
    ("7", "2", "False", "2027-03-01 14:59:00"),
]


def construire_export() -> dict[str, pd.DataFrame]:
    """Mini-export en mémoire, converti avec les mêmes règles que `charger()`."""
    lignes = {
        "utilisateur": [["1", "etudiant", " bts DN", "2026-09-01 08:00:00", "True"]],
        "consentement": [["1", "1", "analyse_resultats", "True", "2026-09-01"]],
        "theme": [["1", "Biochimie"]],
        "contenu": [
            ["1", "quiz", "Quiz", "publie", "True", "2026-08-01", "1", "1", None]
        ],
        "question": [["1", "Q1 ?", "1", "1"], ["2", "Q2 ?", "2", "1"]],
        "tentative": [[*t, "1", "1"] for t in TENTATIVES],
        "reponse": [
            [str(i), correcte, date, tentative, question]
            for i, (tentative, question, correcte, date) in enumerate(REPONSES, 1)
        ],
    }
    export = {}
    for nom_table, colonnes in SCHEMA.items():
        noms = [c for c in colonnes if c not in COLONNES_IDENTITE]
        brut = pd.DataFrame(lignes[nom_table], columns=noms, dtype="string")
        export[nom_table] = pd.DataFrame(
            {c: convertir_colonne(brut[c], colonnes[c]) for c in noms}
        )
    return export


@pytest.fixture
def export_nettoye() -> dict[str, pd.DataFrame]:
    tables, _ = nettoyer(construire_export())
    return tables


def tentative_numero(tables: dict[str, pd.DataFrame], id_: str) -> pd.Series:
    tentative = tables["tentative"]
    return tentative[tentative["id"] == id_].iloc[0]


def test_reponse_en_double_supprimee(export_nettoye: dict[str, pd.DataFrame]) -> None:
    reponse = export_nettoye["reponse"]
    assert (reponse["tentative_id"] == "1").sum() == 2


def test_tentative_en_double_supprimee(export_nettoye: dict[str, pd.DataFrame]) -> None:
    assert "2" not in set(export_nettoye["tentative"]["id"])


def test_reponses_de_la_tentative_en_double_supprimees(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert "2" not in set(export_nettoye["reponse"]["tentative_id"])


def test_dates_inversees_echangees(export_nettoye: dict[str, pd.DataFrame]) -> None:
    debut = tentative_numero(export_nettoye, "3")["date_debut"]
    assert debut == pd.Timestamp("2026-11-01 10:00:00")


def test_date_hors_periode_recalee_en_jours_entiers(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    debut = tentative_numero(export_nettoye, "4")["date_debut"]
    assert debut == pd.Timestamp("2026-12-01 09:00:00")


def test_date_corrigee_signalee(export_nettoye: dict[str, pd.DataFrame]) -> None:
    assert tentative_numero(export_nettoye, "4")["date_corrigee"]


def test_score_recalcule_depuis_les_reponses(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert tentative_numero(export_nettoye, "5")["score_recalcule"] == 50


def test_score_hors_bornes_signale(export_nettoye: dict[str, pd.DataFrame]) -> None:
    assert tentative_numero(export_nettoye, "5")["score_invalide"]


def test_reponse_en_double_ne_compte_pas_dans_le_score(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert tentative_numero(export_nettoye, "1")["score_recalcule"] == 50


def test_duree_longue_gardee_et_signalee(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert tentative_numero(export_nettoye, "7")["duree_suspecte"]


def test_tentative_sans_fin_est_un_abandon(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert tentative_numero(export_nettoye, "6")["statut_tentative"] == "abandon"


def test_tentative_recente_sans_fin_est_en_cours(
    export_nettoye: dict[str, pd.DataFrame],
) -> None:
    assert tentative_numero(export_nettoye, "8")["statut_tentative"] == "en_cours"


def test_formation_normalisee(export_nettoye: dict[str, pd.DataFrame]) -> None:
    assert export_nettoye["utilisateur"]["formation_normalisee"].iloc[0] == "BTS"


def test_tables_recues_non_modifiees() -> None:
    export = construire_export()
    nettoyer(export)
    assert len(export["reponse"]) == len(REPONSES)


# ---------------------------------------------------------------------------
# appliquer_perimetre() : on complète le mini-export avec des cas hors périmètre
# ---------------------------------------------------------------------------


def ajouter_lignes(
    export: dict[str, pd.DataFrame], nom_table: str, lignes: list[list[str | None]]
) -> None:
    """Ajoute des lignes (écrites en texte) à une table du mini-export."""
    colonnes = {
        c: t for c, t in SCHEMA[nom_table].items() if c not in COLONNES_IDENTITE
    }
    brut = pd.DataFrame(lignes, columns=list(colonnes), dtype="string")
    nouvelles = pd.DataFrame(
        {c: convertir_colonne(brut[c], t) for c, t in colonnes.items()}
    )
    export[nom_table] = pd.concat([export[nom_table], nouvelles], ignore_index=True)


@pytest.fixture
def perimetre() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    export = construire_export()
    # 2 : enseignant · 3 : étudiant qui refuse · 4 : refuse puis accepte
    ajouter_lignes(
        export,
        "utilisateur",
        [
            ["2", "enseignant", None, "2026-08-01", "True"],
            ["3", "etudiant", "BUT GB DN", "2026-09-01", "True"],
            ["4", "etudiant", "BTS DN", "2026-09-01", "True"],
        ],
    )
    ajouter_lignes(
        export,
        "consentement",
        [
            ["2", "3", "analyse_resultats", "False", "2026-09-01"],
            ["3", "4", "analyse_resultats", "False", "2026-09-01"],
            ["4", "4", "analyse_resultats", "True", "2026-10-01"],
        ],
    )
    # Contenu 2 : quiz en brouillon, écrit par l'enseignant
    ajouter_lignes(
        export,
        "contenu",
        [
            [
                "2",
                "quiz",
                "Brouillon",
                "brouillon",
                "False",
                "2026-08-01",
                "2",
                "1",
                None,
            ]
        ],
    )
    ajouter_lignes(export, "question", [["3", "Q ?", "1", "2"]])
    ajouter_lignes(
        export,
        "tentative",
        [
            ["20", "2026-10-05 10:00:00", "2026-10-05 10:05:00", "50.0", "2", "1"],
            ["30", "2026-10-05 10:00:00", "2026-10-05 10:05:00", "50.0", "3", "1"],
            ["40", "2026-10-05 10:00:00", "2026-10-05 10:05:00", "50.0", "4", "1"],
            ["50", "2026-10-05 10:00:00", "2026-10-05 10:05:00", "0.0", "1", "2"],
        ],
    )
    tables, _ = nettoyer(export)
    return appliquer_perimetre(tables)


def test_tentative_d_enseignant_exclue(perimetre: tuple[pd.DataFrame, ...]) -> None:
    assert "20" not in set(perimetre[0]["id"])


def test_tentative_sur_quiz_non_publie_exclue(
    perimetre: tuple[pd.DataFrame, ...],
) -> None:
    assert "50" not in set(perimetre[0]["id"])


def test_etudiant_qui_refuse_exclu(perimetre: tuple[pd.DataFrame, ...]) -> None:
    assert "30" not in set(perimetre[0]["id"])


def test_dernier_choix_de_consentement_retenu(
    perimetre: tuple[pd.DataFrame, ...],
) -> None:
    assert "40" in set(perimetre[0]["id"])


def test_rang_tentative_suit_les_dates_corrigees(
    perimetre: tuple[pd.DataFrame, ...],
) -> None:
    tentatives = perimetre[0].set_index("id")
    assert tentatives.loc["3", "rang_tentative"] == 2


def test_contenu_de_base_attribue_a_la_plateforme(
    perimetre: tuple[pd.DataFrame, ...],
) -> None:
    assert set(perimetre[0]["type_auteur"]) == {"plateforme"}


def test_bilan_compte_chaque_exclusion(perimetre: tuple[pd.DataFrame, ...]) -> None:
    assert perimetre[2]["tentatives_exclues"].sum() == 3


def test_tentative_eclair_signalee() -> None:
    export = construire_export()
    ajouter_lignes(
        export,
        "tentative",
        [["9", "2027-04-01 10:00:00", "2027-04-01 10:00:40", "50.0", "1", "1"]],
    )
    tables, _ = nettoyer(export)
    assert tentative_numero(tables, "9")["tentative_eclair"]


def test_tentative_normale_non_eclair(export_nettoye: dict[str, pd.DataFrame]) -> None:
    assert not tentative_numero(export_nettoye, "1")["tentative_eclair"]
