import streamlit as st
import pandas as pd
import numpy as np

from src.nettoyage import charger, nettoyer

tables, rapport = charger()
tables_propres, bilan = nettoyer(tables)

st.title("EDA Dietetic Master")
st.write("Bienvenue sur le Dashboard de Dietetic Master. Vous pouvez accéder aux différentes sections via le menu latéral ou en sélectionnant un des boutons ci-dessous.")

# st.button("Statistiques", type="primary")

if st.button("Statistiques", type="primary"):
    st.switch_page("stats.py")

