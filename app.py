import os

import streamlit as st


st.set_page_config(
    page_title="Ticket Manager AI",
    page_icon="TM",
    layout="wide",
)

st.title("Ticket Manager AI")
st.caption("Monitoramento operacional de Service Desk")

st.write("Use o menu lateral para abrir o Dashboard Executivo ou a Performance da Equipe.")

database_path = os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db")
st.caption(f"Fonte de dados: {database_path}")
