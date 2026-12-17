import os
from datetime import date, timedelta

import plotly.express as px
import streamlit as st

from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    agent_interactions_by_day,
    load_filter_options,
    performance_summary,
    ranking,
)


st.set_page_config(page_title="Performance da Equipe", page_icon="TM", layout="wide")
st.title("Performance da Equipe")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
options = load_filter_options(repository)

st.sidebar.header("Filtros")
period = st.sidebar.date_input(
    "Período",
    value=(date.today() - timedelta(days=29), date.today()),
)
if isinstance(period, tuple) and len(period) == 2:
    start_date, end_date = period
else:
    start_date = date.today() - timedelta(days=29)
    end_date = date.today()

tecnicos = st.sidebar.multiselect("Técnico", options["tecnicos"], default=options["tecnicos_ativos"])
categorias = st.sidebar.multiselect("Categoria", options["categorias"])
situacoes = st.sidebar.multiselect("Situação", options["situacoes"])
statuses = st.sidebar.multiselect("Status", options["status"])

filters = DashboardFilters(
    start_date=start_date,
    end_date=end_date,
    tecnicos=tecnicos,
    categorias=categorias,
    situacoes=situacoes,
    statuses=statuses,
)
frame, totals = performance_summary(repository, filters)
daily, interaction_table = agent_interactions_by_day(repository, filters)

left, middle, right = st.columns(3)
left.metric("Chamados com primeira interação", totals["chamados_primeira_interacao"])
middle.metric("Interações de usuário/cliente", totals["interacoes_usuario"])
right.metric("Interações de atendente/agente", totals["interacoes_agente"])

st.subheader("Interações por técnico e dia")
if daily.empty:
    st.info("Nenhuma interação de atendente encontrada no período filtrado.")
else:
    value_columns = [column for column in daily.columns if column != "data"]
    if value_columns:
        fig = px.line(daily, x="data", y=value_columns, markers=True)
        fig.update_layout(xaxis_title="Data", yaxis_title="Interações", legend_title="Técnico")
        st.plotly_chart(fig, use_container_width=True)

st.dataframe(interaction_table, use_container_width=True, hide_index=True)

if frame.empty:
    st.info("Nenhum técnico com chamados encontrados no período selecionado.")
else:
    st.subheader("Indicadores por técnico")
    st.dataframe(
        frame.sort_values("chamados_resolvidos", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    productivity = ranking(frame, "chamados_resolvidos")
    satisfaction = ranking(frame, "satisfacao")
    fastest = ranking(frame, "tempo_medio_resolucao", ascending=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**Maior produtividade**")
        if productivity.empty:
            st.caption("Sem dados suficientes")
        else:
            fig = px.bar(productivity, x="chamados_resolvidos", y="tecnico", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("**Melhor satisfação**")
        if satisfaction.empty:
            st.caption("Sem dados suficientes")
        else:
            fig = px.bar(satisfaction, x="satisfacao", y="tecnico", orientation="h")
            st.plotly_chart(fig, use_container_width=True)

    with col3:
        st.markdown("**Menor tempo médio**")
        if fastest.empty:
            st.caption("Sem dados suficientes")
        else:
            fig = px.bar(fastest, x="tempo_medio_resolucao", y="tecnico", orientation="h")
            st.plotly_chart(fig, use_container_width=True)
