import os
from dataclasses import replace
from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import select

from config.sla import SLA_ATTENDANCE_HOURS, SLA_RESOLUTION_HOURS, SLA_TARGET_PERCENT, SLA_TIME_BASIS
from database.models import TicketDetail
from components.escopo import COORTE_DO_PERIODO, HISTORICO, count_backlog, render_selo
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from components.formatacao import percentual
from database.repository import Repository
from services.indicadores import (
    sla_by_dimension,
    sla_evaluations,
    sla_monthly_trend,
    sla_summary,
)


st.set_page_config(page_title="SLA", page_icon="TM", layout="wide")
st.title("SLA")
st.caption(f"Metas: atendimento em até {SLA_ATTENDANCE_HOURS}h e resolução em até {SLA_RESOLUTION_HOURS}h ({SLA_TIME_BASIS}).")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date

# Carrega a população filtrada completa; a coorte é aplicada pelos eventos de resposta/fechamento.
all_time_filters = replace(filters, start_date=date(1900, 1, 1), end_date=date(2100, 12, 31))
tickets = load_tickets_cached(repository, all_time_filters)
exibir_contador(len(tickets), count_backlog(tickets))
if not tickets:
    estado_vazio("sla")
    st.stop()

ticket_ids = [ticket.ticket_id for ticket in tickets]
with repository.session() as session:
    details = list(session.scalars(select(TicketDetail).where(TicketDetail.ticket_id.in_(ticket_ids))).all()) if ticket_ids else []
first_replies = {detail.ticket_id: detail.first_reply_date for detail in details}
evaluations = sla_evaluations(tickets, first_replies, start_date, end_date)
attendance = sla_summary(evaluations, "resultado_atendimento")
resolution = sla_summary(evaluations, "resultado_resolucao")

def percent(value: float | None) -> str:
    return percentual(value)


def gauge(title: str, summary: dict[str, int | float | None]) -> go.Figure:
    if summary["percentual"] is None:
        figure = go.Figure(go.Indicator(mode="number", value=0, number={"suffix": "%"}, title={"text": f"{title}<br><sup>Indisponível</sup>"}))
    else:
        figure = go.Figure(go.Indicator(
            mode="gauge+number", value=summary["percentual"], number={"suffix": "%"}, title={"text": title},
            gauge={"axis": {"range": [0, 100]}, "threshold": {"line": {"color": "#2E7D32", "width": 4}, "value": SLA_TARGET_PERCENT},
                   "steps": [{"range": [0, 90], "color": "#FFCDD2"}, {"range": [90, 95], "color": "#FFF9C4"}, {"range": [95, 100], "color": "#C8E6C9"}]},
        ))
    figure.update_layout(height=260, margin={"l": 20, "r": 20, "t": 55, "b": 10})
    return figure


render_selo(COORTE_DO_PERIODO, int(attendance["avaliados"]) + int(resolution["avaliados"]))
left, right = st.columns(2)
with left:
    st.plotly_chart(gauge("SLA Atendimento", attendance), use_container_width=True)
    st.caption(f"{attendance['ok']} OK de {attendance['avaliados']} avaliados")
with right:
    st.plotly_chart(gauge("SLA Resolução", resolution), use_container_width=True)
    st.caption(f"{resolution['ok']} OK de {resolution['avaliados']} avaliados")

render_selo(HISTORICO, len(tickets))
cards = st.columns(4)
cards[0].metric("Violações de atendimento", attendance["nok"])
cards[1].metric("Violações de resolução", resolution["nok"])
cards[2].metric("Em curso", attendance["em_curso"] + resolution["em_curso"])
cards[3].metric("Dados insuficientes", attendance["dados_insuficientes"] + resolution["dados_insuficientes"])

st.subheader("Tendência mensal de SLA")
render_selo(COORTE_DO_PERIODO, int(attendance["avaliados"]) + int(resolution["avaliados"]))
trend = sla_monthly_trend(evaluations)
if trend.empty:
    st.info("Não há avaliações de SLA no período selecionado.")
else:
    fig = px.line(trend, x="mes", y="percentual", color="tipo", markers=True, range_y=[0, 100], labels={"mes": "Mês", "percentual": "SLA (%)", "tipo": "Métrica"})
    fig.add_hline(y=SLA_TARGET_PERCENT, line_dash="dash", line_color="#2E7D32", annotation_text="Meta 95%")
    st.plotly_chart(fig, use_container_width=True)

technician = sla_by_dimension(evaluations, "tecnico")
category = sla_by_dimension(evaluations, "categoria")
left, right = st.columns(2)
with left:
    st.subheader("Ranking SLA por técnico")
    render_selo(HISTORICO, len(tickets))
    if technician.empty:
        st.info("Sem técnicos para exibir.")
    else:
        ranking = technician.sort_values(["sla_resolucao", "sla_atendimento", "violacoes"], ascending=[True, True, False], na_position="last")
        st.dataframe(ranking, use_container_width=True, hide_index=True)
with right:
    st.subheader("SLA por categoria")
    render_selo(HISTORICO, len(tickets))
    if category.empty:
        st.info("Sem categorias para exibir.")
    else:
        fig = px.bar(category, x="categoria", y=["sla_atendimento", "sla_resolucao"], barmode="group", range_y=[0, 100], labels={"value": "SLA (%)", "categoria": "Categoria", "variable": "Métrica"})
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Detalhamento de avaliações")
render_selo(HISTORICO, len(evaluations))
if evaluations.empty:
    st.info("Nenhum chamado encontrado para os filtros selecionados.")
else:
    detail = evaluations.rename(columns={
        "protocolo": "Protocolo", "tecnico": "Técnico", "categoria": "Categoria", "abertura": "Abertura",
        "primeira_resposta": "Primeira resposta", "fechamento": "Fechamento", "horas_atendimento": "Horas atendimento",
        "horas_resolucao": "Horas resolução", "resultado_atendimento": "SLA Atendimento", "resultado_resolucao": "SLA Resolução",
    }).drop(columns="ticket_id")
    st.dataframe(detail, use_container_width=True, hide_index=True)
