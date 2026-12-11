from dash import Dash, dash_table, html, dcc
import plotly.express as px
import pandas as pd
from dash import callback, Output, Input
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

liste_themes = df_theme["libelle"].unique().tolist()

date_du_jour = pd.Timestamp.now().date().strftime('%d/%m/%Y')

app = Dash()

app.layout = html.Div([
    html.H1("EDA Dietetic Master - Dash App"),
    html.H2("Titre 2"),
    html.P("Sélectionnez un rôle pour filtrer le tableau ci-dessous."),
    dcc.Dropdown(
        id="role-select",
        options=[{"label": i, "value": i} for i in ["Aucun"] + df_utilisateur["role"].unique().tolist() + ["Tous"]],
        value="Aucun"
    ),
    html.P(id="role-affiche"),

    

    dash_table.DataTable(
        id="example-table",
        columns=[{"name": i, "id": i} for i in df_utilisateur.columns],
        data=df_utilisateur.to_dict("records")
    ),

    html.P("Ci-dessous un graphique d'exemple "),
    dcc.Graph(id="example-graph", figure=px.bar(x=["A", "B", "C"], y=[1, 3, 2]))
])


@callback(
    Output("role-affiche", "children"),
    Output("example-table", "data"),
    Input("role-select", "value"),
)
def afficher_role(role: str) -> tuple[str, list[dict]]:
    """Met à jour le texte et le tableau selon le rôle choisi."""
    if role == "Aucun":
        return "Aucun rôle sélectionné", []
    if role == "Tous":
        df_filtre = df_utilisateur
    else:
        df_filtre = df_utilisateur[df_utilisateur["role"] == role]

    texte = f"Rôle sélectionné : {role} ({len(df_filtre)} {'utilisateurs' if len(df_filtre) > 1 else 'utilisateur'})"
    return texte, df_filtre.to_dict("records")


if __name__ == "__main__":
    app.run(debug=True, reloader_type="stat")

