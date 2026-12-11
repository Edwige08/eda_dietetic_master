import sys
from pathlib import Path

import streamlit as st

# Streamlit ne met que streamlit_app/ dans sys.path : on ajoute la racine du projet
# pour que les pages puissent faire « from src.nettoyage import ... ».
RACINE_PROJET = Path(__file__).resolve().parent.parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

accueil = st.Page("accueil.py", title="Accueil", icon="🏠")
stats = st.Page("stats.py", title="Statistiques", icon="📊")

pg = st.navigation([accueil, stats], position="sidebar")
pg.run()

