import os
from dataclasses import replace
from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.escopo import COORTE_DO_PERIODO, count_backlog, render_selo
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from components.formatacao import percentual
from database.repository import Repository
from services.indicadores import (
    demand_cohort,
    demand_distribution,
    demand_monthly_growth,
    demand_monthly_series,
    demand_pareto,
    demand_summary,
)


st.set_page_config(page_title="Demandas", page_icon="TM", layout="wide")
st.title("Demandas")
st.caption("Demandas originadas por chamados abertos no período selecionado.")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date

# A origem é data de abertura; a leitura ampla garante também chamados já fechados depois do período.
all_time_filters = replace(filters, start_date=date(1900, 1, 1), end_date=date(2100, 12, 31))
tickets = demand_cohort(load_tickets_cached(repository, all_time_filters), start_date, end_date)
exibir_contador(len(tickets), count_backlog(tickets))
if not tickets:
    estado_vazio("demandas")
    st.stop()

summary = demand_summary(tickets, start_date, end_date)
pareto = demand_pareto(tickets)

def percent(value: float | None) -> str:
    return percentual(value)


render_selo(COORTE_DO_PERIODO, len(tickets))
cards = st.columns(4)
cards[0].metric("Chamados abertos", summary["total"])
cards[1].metric("Categorias distintas", summary["categorias_distintas"])
cards[2].metric("Categoria líder", summary["categoria_lider"] or "Indisponível", summary["volume_categoria_lider"])
cards[3].metric("Crescimento mensal", percent(summary["crescimento_mensal"]))

render_selo(COORTE_DO_PERIODO, len(tickets))
st.subheader("Pareto de categorias")
if pareto.empty:
    st.info("Nenhum chamado com data de abertura foi encontrado para os filtros selecionados.")
else:
    fig = go.Figure()
    fig.add_bar(x=pareto["categoria"], y=pareto["volume"], name="Chamados", marker_color="#4C78A8")
    fig.add_scatter(x=pareto["categoria"], y=pareto["acumulado"], name="Acumulado", mode="lines+markers", yaxis="y2", line={"color": "#E45756"})
    fig.add_hline(y=80, line_dash="dash", line_color="#757575", annotation_text="80%", yref="y2")
    fig.update_layout(
        yaxis={"title": "Chamados"},
        yaxis2={"title": "Acumulado (%)", "overlaying": "y", "side": "right", "range": [0, 100]},
        xaxis_title="Categoria",
    )
    st.plotly_chart(fig, use_container_width=True)

categories = demand_distribution(tickets, "categoria_nome", "Sem categoria")
departments = demand_distribution(tickets, "departamento_nome", "Sem departamento")
requesters = demand_distribution(tickets, "cliente_nome", "Sem solicitante")
left, right = st.columns(2)
with left:
    st.subheader("Demandas por categoria")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    if categories:
        fig = px.treemap(names=list(categories), parents=[""] * len(categories), values=list(categories.values()))
        fig.update_traces(textinfo="label+value+percent root")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem categorias para exibir.")
with right:
    st.subheader("Top 10 categorias")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    top_categories = pareto.head(10).copy()
    if top_categories.empty:
        st.info("Sem categorias para exibir.")
    else:
        top_categories["representatividade"] = top_categories["representatividade"].map(lambda value: f"{value:.1f}%")
        st.dataframe(top_categories.rename(columns={"categoria": "Categoria", "volume": "Chamados", "representatividade": "Participação", "acumulado": "Acumulado (%)"})[["Categoria", "Chamados", "Participação"]], use_container_width=True, hide_index=True)

render_selo(COORTE_DO_PERIODO, len(tickets))
st.subheader("Evolução mensal por categoria")
series = demand_monthly_series(tickets, start_date, end_date)
if series.empty:
    st.info("Sem dados de abertura para exibir evolução mensal.")
else:
    fig = px.line(series, x="mes", y="volume", color="categoria", markers=True, labels={"mes": "Mês", "volume": "Chamados", "categoria": "Categoria"})
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Volume por departamento")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    if departments:
        frame = {"Departamento": list(departments), "Chamados": list(departments.values())}
        fig = px.bar(frame, x="Chamados", y="Departamento", orientation="h")
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem departamentos para exibir.")
with right:
    st.subheader("Top 10 solicitantes")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    if requesters:
        frame = {"Solicitante": list(requesters)[:10], "Chamados": list(requesters.values())[:10]}
        fig = px.bar(frame, x="Chamados", y="Solicitante", orientation="h")
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem solicitantes para exibir.")

growth = demand_monthly_growth(tickets, start_date, end_date)
if not growth.empty:
    render_selo(COORTE_DO_PERIODO, len(tickets))
    with st.expander("Volume e crescimento mensal", expanded=False):
        display = growth.copy()
        display["crescimento"] = display["crescimento"].map(percent)
        st.dataframe(display.rename(columns={"mes": "Mês", "volume": "Chamados", "crescimento": "Crescimento"}), use_container_width=True, hide_index=True)
