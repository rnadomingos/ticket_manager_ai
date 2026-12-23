import streamlit as st

from components.escopo import ocultar_botoes_streamlit


def render_home() -> None:
    st.set_page_config(
        page_title="Ticket Manager AI",
        page_icon="TM",
        layout="wide",
    )
    ocultar_botoes_streamlit()
    st.title("Ticket Manager AI")
    st.caption("Monitoramento operacional de Service Desk")
    st.write(
        "Use o menu lateral para navegar pelas visões: Executivo, Operação "
        "(Backlog & Idade, Gargalos e SLA), Demandas, Desempenho e as áreas "
        "de Compras e RH."
    )


# Navegação agrupada por pergunta de gestão (Blueprint 16, seção 6).
pages = {
    "Visão Geral": [
        st.Page(render_home, title="Ticket Manager AI", default=True),
        st.Page("pages/1_Executivo.py", title="Executivo"),
    ],
    "Operação": [
        st.Page("pages/4_Backlog_Idade.py", title="Backlog & Idade"),
        st.Page("pages/7_Gargalos.py", title="Gargalos"),
        st.Page("pages/5_SLA.py", title="SLA"),
    ],
    "Demanda": [
        st.Page("pages/6_Demandas.py", title="Demandas"),
    ],
    "Equipe": [
        st.Page("pages/2_Desempenho.py", title="Desempenho"),
    ],
    "Áreas": [
        st.Page("pages/3_Compras.py", title="Compras"),
        st.Page("pages/8_RH.py", title="RH"),
    ],
    "Administração": [
        st.Page("pages/9_Gestao_Tecnicos.py", title="Gestão de Técnicos"),
    ],
}

st.navigation(pages).run()
