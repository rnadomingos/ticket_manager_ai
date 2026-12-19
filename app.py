import os

import streamlit as st


def render_home() -> None:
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


pages = [
    st.Page(render_home, title="Ticket Manager AI", default=True),
    st.Page("pages/1_Dashboard.py", title="Dashboard"),
    st.Page("pages/2_Performance.py", title="Performance"),
    st.Page("pages/3_Compras.py", title="Compras"),
    st.Page("pages/4_Aging.py", title="Aging"),
    st.Page("pages/4_Gestao_Tecnicos.py", title="Gestao Tecnicos"),
    st.Page("pages/5_SLA.py", title="SLA"),
    st.Page("pages/6_Demandas.py", title="Demandas"),
    st.Page("pages/7_Gargalos.py", title="Dashboard Gargalos"),
    st.Page("pages/8_RH.py", title="Dashboard RH"),
]

st.navigation(pages).run()