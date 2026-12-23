import os

import plotly.express as px
import streamlit as st

from components.escopo import COORTE_DO_PERIODO, POPULACAO_OPERACIONAL, count_backlog, render_selo
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from database.repository import Repository
from services.indicadores import (
    agent_interactions_by_day,
    performance_summary,
    ranking,
)


st.set_page_config(page_title="Desempenho", page_icon="TM", layout="wide")
st.title("Desempenho")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
tickets = load_tickets_cached(repository, filters)
exibir_contador(len(tickets), count_backlog(tickets))
if not tickets:
    estado_vazio("desempenho")
    st.stop()

frame, totals = performance_summary(repository, filters)
daily, interaction_table = agent_interactions_by_day(repository, filters)

render_selo(COORTE_DO_PERIODO, len(tickets))
left, middle, right = st.columns(3)
left.metric("Chamados com primeira interação", totals["chamados_primeira_interacao"])
middle.metric("Interações de usuário/cliente", totals["interacoes_usuario"])
right.metric("Interações de atendente/agente", totals["interacoes_agente"])

st.subheader("Interações por técnico e dia")
render_selo(COORTE_DO_PERIODO, len(tickets))
if daily.empty:
    st.info("Nenhuma interação de atendente encontrada no período filtrado.")
else:
    value_columns = [column for column in daily.columns if column != "data"]
    if value_columns:
        fig = px.line(daily, x="data", y=value_columns, markers=True)
        fig.update_layout(xaxis_title="Data", yaxis_title="Interações", legend_title="Técnico")
        st.plotly_chart(fig, use_container_width=True)

render_selo(COORTE_DO_PERIODO, len(interaction_table))
st.dataframe(interaction_table, use_container_width=True, hide_index=True)

if frame.empty:
    st.info("Nenhum técnico com chamados encontrados no período selecionado.")
else:
    st.subheader("Indicadores por técnico")
    render_selo(POPULACAO_OPERACIONAL, len(tickets))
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
