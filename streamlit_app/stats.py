import streamlit as st
import pandas as pd
import numpy as np

from src.nettoyage import charger, nettoyer

tables, rapport = charger()
tables_propres, bilan = nettoyer(tables)

df_consentement = tables_propres["consentement"]
df_contenu = tables_propres["contenu"]
df_question = tables_propres["question"]
df_reponse = tables_propres["reponse"]
df_tentative = tables_propres["tentative"]
df_theme = tables_propres["theme"]
df_utilisateur = tables_propres["utilisateur"]

nbre_utilisateurs = df_utilisateur.count()["id"]
nbre_utilisateurs_enseignants = df_utilisateur[df_utilisateur["role"] == "enseignant"].shape[0]
nbre_utilisateurs_etudiants = df_utilisateur[df_utilisateur["role"] == "etudiant"].shape[0]
nbre_utilisateurs_admin = df_utilisateur[df_utilisateur["role"] == "admin"].shape[0]
nbre_utilisateurs_etudiants_bts = df_utilisateur[(df_utilisateur["role"] == "etudiant") & (df_utilisateur["formation_normalisee"] == "BTS")].shape[0]
nbre_utilisateurs_etudiants_but = df_utilisateur[(df_utilisateur["role"] == "etudiant") & (df_utilisateur["formation_normalisee"] == "BUT")].shape[0]
nbre_utilisateurs_etudiants_autres = df_utilisateur[(df_utilisateur["role"] == "etudiant") & (~df_utilisateur["formation_normalisee"].isin(["BTS", "BUT"]))].shape[0]

tentatives_join_utilisateurs = df_tentative.merge(
    df_utilisateur[["id", "formation_normalisee"]],
    left_on="utilisateur_id",
    right_on="id",
    how="left"
)
tentatives_bts = tentatives_join_utilisateurs[tentatives_join_utilisateurs["formation_normalisee"] == "BTS"]
tentatives_but = tentatives_join_utilisateurs[tentatives_join_utilisateurs["formation_normalisee"] == "BUT"]
tentatives_autres = tentatives_join_utilisateurs[~tentatives_join_utilisateurs["formation_normalisee"].isin(["BTS", "BUT"])]

liste_themes = df_theme["libelle"].unique().tolist()

date_du_jour = pd.Timestamp.now().date().strftime('%d/%m/%Y')

st.title("EDA Dietetic Master - Stats")


tab1, tab2, tab3, tab4 = st.tabs(["Utilisateurs", "Tentatives", "Themes", "Tests"])

# ------------------------- #
#    ONGLET UTILISATEURS    # ------------------------------------------
# ------------------------- #
with tab1:
    st.header(f"Données utilisateurs au {date_du_jour}")

    # ---------------------------- #
    #       DONNEES GENERALES      #
    # ---------------------------- #
    st.subheader(f"Nombre total d'utilisateurs inscrits : {nbre_utilisateurs}")

    st.write("Tableau récapitulatif par rôle :")
    st.table(
        df_utilisateur
        .groupby("role")
        .size()
        .reset_index(name="nb total")
    )
    
    st.write("Répartition des types de formations pour les étudiants :")
    st.table(
        df_utilisateur
        .groupby("role")["formation_normalisee"]
        .value_counts()
        .unstack(fill_value=0)
        .style.background_gradient(cmap="YlOrRd")
    )
    
    st.write("Graphique de la répartition des types de formations pour les étudiants :")
    formation_counts = df_utilisateur.groupby("role")["formation_normalisee"].value_counts().unstack(fill_value=0)
    formation_counts["total"] = formation_counts.sum(axis=1)
    formation_counts = formation_counts.loc["etudiant", ["BTS", "BUT", "inconnue"]]
    st.bar_chart(formation_counts)

    st.write("Répartition des roles :")
    st.markdown(f"- {nbre_utilisateurs_enseignants} enseignants\n"
                f"- {nbre_utilisateurs_etudiants} étudiants\n"
                f"- {nbre_utilisateurs_admin} administrateurs")

    st.write("Formations des étudiants : ")
    st.markdown(f"- {nbre_utilisateurs_etudiants_bts} étudiants en BTS\n"
                f"- {nbre_utilisateurs_etudiants_but} étudiants en BUT\n"
                f"- {nbre_utilisateurs_etudiants_autres} étudiants sans formation renseignée")

    # ---------------------------- #
    #    LISTE DES UTILISATEURS    #
    # ---------------------------- #
    st.subheader("Liste des utilisateurs")
    st.selectbox(
        label="Afficher la liste des utilisateurs pour le rôle suivant :",
        options=["Aucun"] + df_utilisateur["role"].unique().tolist() + ["Tous"],
        index=0,
        key="role_select"
    )

    if st.session_state.role_select != "Aucun":
        if st.session_state.role_select == "Tous":
            st.write(f"nombre total d'utilisateurs : {nbre_utilisateurs}")
            st.dataframe(df_utilisateur)
        else:
            st.write(f"nombre total d'utilisateurs pour le rôle {st.session_state.role_select} : {df_utilisateur[df_utilisateur['role'] == st.session_state.role_select].shape[0]}")
            st.dataframe(df_utilisateur[df_utilisateur["role"] == st.session_state.role_select])
            st.table(df_utilisateur)

    # st.subheader(f"Liste des utilisateurs au {date_du_jour} : {nbre_utilisateurs}")
    # st.dataframe(tables_propres["utilisateur"])

    # st.subheader("Valeurs perdues à la conversion")
    # st.dataframe(rapport)

# ------------------------- #
#     ONGLET TENTATIVES     # ------------------------------------------
# ------------------------- #
with tab2:
    st.header(f"Données sur les tentatives au {date_du_jour}")
    st.dataframe(df_tentative)
    st.write(f"Nombre de tentatives : {df_tentative.shape[0]}")
    st.write(f"Eleves de BTS ({nbre_utilisateurs_etudiants_bts}) : {tentatives_bts.shape[0]} tentatives, soit en moyenne {tentatives_bts.shape[0] / nbre_utilisateurs_etudiants_bts if nbre_utilisateurs_etudiants_bts > 0 else 0:.2f} tentatives par élève")
    st.write(f"Eleves de BUT ({nbre_utilisateurs_etudiants_but}) : {tentatives_but.shape[0]} tentatives, soit en moyenne {tentatives_but.shape[0] / nbre_utilisateurs_etudiants_but if nbre_utilisateurs_etudiants_but > 0 else 0:.2f} tentatives par élève")
    st.write(f"Autres élèves ({nbre_utilisateurs_etudiants_autres}) : {tentatives_autres.shape[0]} tentatives, soit en moyenne {tentatives_autres.shape[0] / nbre_utilisateurs_etudiants_autres if nbre_utilisateurs_etudiants_autres > 0 else 0:.2f} tentatives par élève")
    st.write(f"")

# ------------------------- #
#       ONGLET THEMES       # ------------------------------------------
# ------------------------- #
with tab3:
    # st.write(f"Liste des thèmes proposés : {liste_themes}")
    # st.write(f"Nombre de thèmes proposés : {len(liste_themes)}")
    # liste_themes = df_theme["nom"].unique().tolist()
    # st.write(f"test : {df_theme["libelle"]}")
    st.dataframe(df_theme)
    # st.dataframe(df_theme["libelle"])
    st.write(f"Liste des thèmes proposés : {df_theme.shape[0]}")
    for theme in liste_themes:
        st.write(f"- {theme}")
    st.dataframe(df_tentative)

    # lien entre les thèmes et le score :
    for theme in liste_themes:
        st.write(f"Thème : {df_theme[df_theme['libelle'] == theme]['libelle'].values[0]}")
        st.write(f"Nombre de tentatives : {df_tentative[df_tentative['theme'] == theme].shape[0]}")
        st.write(f"Score moyen : {df_tentative[df_tentative['theme'] == theme]['score'].mean() if df_tentative[df_tentative['theme'] == theme].shape[0] > 0 else 0:.2f}")
        st.write("")




# ------------------------- #
#        ONGLET TEST        # ------------------------------------------
# ------------------------- #
with tab4:
    st.header("Titre")
    st.subheader("Sous-titre")
    st.write("Texte")
    
    st.write("Tableau récapitulatif des formations par rôle (mise en forme avec style) :")
    st.table(
        df_utilisateur
        .groupby("role")["formation_normalisee"]
        .value_counts()
        .unstack(fill_value=0)
        .style.background_gradient(cmap="YlOrRd")
    )
    # st.snow()
    # st.balloons()
    # st.dataframe(tables_propres["test"])