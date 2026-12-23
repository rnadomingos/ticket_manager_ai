import os
from dataclasses import replace
from datetime import date

import plotly.express as px
import streamlit as st
from sqlalchemy import select

from database.models import TicketCustomFieldValue
from components.escopo import COORTE_DO_PERIODO, count_backlog, render_selo
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from components.formatacao import dias as formatar_dias
from database.repository import Repository
from services.indicadores import (
    RH_CATEGORIES,
    rh_closed_cohort,
    rh_cohort,
    rh_monthly_timeline,
    rh_pending_accesses,
    rh_pending_equipment,
    rh_summary,
    rh_ticket_details,
)


st.set_page_config(page_title="RH", page_icon="TM", layout="wide")
st.title("RH")
st.caption("Coorte por data de abertura; fechamentos contabilizados pela data de fechamento. Não há percentual de SLA aprovado.")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date
st.caption("Filtros desta visão:")
categorias_rh = st.multiselect("Categoria RH", RH_CATEGORIES, default=list(RH_CATEGORIES))
# Filtro local intersecta com a categoria global, sem mudar seu significado.
categorias_efetivas = (
    [categoria for categoria in categorias_rh if categoria in filters.categorias]
    if filters.categorias
    else list(categorias_rh)
)
filters = replace(filters, categorias=categorias_efetivas)

all_time_filters = replace(filters, start_date=date(1900, 1, 1), end_date=date(2100, 12, 31))
loaded_tickets = load_tickets_cached(repository, all_time_filters)
open_cohort = rh_cohort(loaded_tickets, start_date, end_date)
closed_cohort = rh_closed_cohort(loaded_tickets, start_date, end_date)
exibir_contador(len(open_cohort) + len(closed_cohort), count_backlog(open_cohort))
if not open_cohort and not closed_cohort:
    estado_vazio("rh")
    st.stop()

with repository.session() as session:
    ticket_ids = {ticket.ticket_id for ticket in [*open_cohort, *closed_cohort]}
    custom_field_rows = list(session.scalars(select(TicketCustomFieldValue)).all()) if ticket_ids else []
custom_fields: dict[str, dict[str, str | None]] = {}
for row in custom_field_rows:
    if row.ticket_id not in ticket_ids:
        continue
    if row.label and row.label.strip().casefold() in {
        "equipamento-software",
        "acessos novo funcionário",
    }:
        custom_fields.setdefault(row.ticket_id, {})[row.label.strip()] = row.value

summary = rh_summary(open_cohort, date.today(), custom_fields, closed_cohort)

def days(value: float | None) -> str:
    return formatar_dias(value)

render_selo(COORTE_DO_PERIODO, len(open_cohort))
cards = st.columns(5)
cards[0].metric("Admissões em aberto", summary["admissoes_abertas"])
cards[1].metric("Desligamentos pendentes", summary["desligamentos_pendentes"])
cards[2].metric("Equipamentos pendentes", summary["equipamentos_pendentes"])
cards[3].metric("Acessos pendentes", summary["acessos_pendentes"])
cards[4].metric("Tempo médio de onboarding", days(summary["tempo_medio_onboarding"]))

if summary["dados_insuficientes"]:
    st.caption(f"Dados insuficientes para tempo: {summary['dados_insuficientes']} chamado(s).")
st.caption(
    f"Mediana: {days(summary['tempo_mediano_onboarding'])} | "
    f"Máximo: {days(summary['tempo_maximo_onboarding'])} | Sem percentual SLA"
)

st.subheader("Funil admissional")
render_selo(COORTE_DO_PERIODO, len(open_cohort))
admissions = [ticket for ticket in open_cohort if (ticket.categoria_nome or "").strip().casefold() == "novo funcionário"]
equipment = rh_pending_equipment(admissions, custom_fields)
accesses = rh_pending_accesses(admissions, custom_fields)
closed_admissions = [
    ticket for ticket in closed_cohort
    if (ticket.categoria_nome or "").strip().casefold() == "novo funcionário"
]
stages = [
    ("Solicitação registrada", len(admissions)),
    ("Equipamento pendente", len(equipment)),
    ("Acessos pendentes", len(accesses)),
    ("Chamados fechados no período", min(len(closed_admissions), len(admissions))),
]
previous = stages[0][1]
capped_stages = []
for name, count in stages:
    count = min(count, previous)
    capped_stages.append((name, count))
    previous = count

funil = {"etapa": [name for name, _ in capped_stages], "chamados": [count for _, count in capped_stages]}
if not any(funil["chamados"]):
    st.info("Não há solicitações RH admissionais no período e filtros selecionados.")
else:
    fig = px.funnel(funil, x="chamados", y="etapa", text="chamados")
    fig.update_layout(yaxis_title=None)
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Timeline mensal")
render_selo(COORTE_DO_PERIODO, len(open_cohort) + len(closed_cohort))
timeline = rh_monthly_timeline(open_cohort, closed_cohort, start_date, end_date)
if timeline.empty:
    st.info("Sem dados de abertura ou fechamento para exibir a timeline.")
else:
    fig = px.line(
        timeline,
        x="mes",
        y=["admissoes_abertas", "desligamentos_abertos", "movimentacoes_abertas", "fechamentos"],
        markers=True,
        labels={
            "mes": "Mês", "value": "Chamados", "variable": "Evento",
            "admissoes_abertas": "Admissões abertas",
            "desligamentos_abertos": "Desligamentos abertos",
            "movimentacoes_abertas": "Movimentações abertas",
            "fechamentos": "Chamados fechados",
        },
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Entradas, saídas e movimentações por mês")
render_selo(COORTE_DO_PERIODO, len(open_cohort) + len(closed_cohort))
if timeline.empty:
    st.info("Sem dados mensais para exibir.")
else:
    entries = timeline.melt(
        id_vars="mes",
        value_vars=["admissoes_abertas", "desligamentos_abertos", "movimentacoes_abertas"],
        var_name="tipo",
        value_name="chamados",
    )
    names = {
        "admissoes_abertas": "Entradas",
        "desligamentos_abertos": "Saídas",
        "movimentacoes_abertas": "Movimentações",
    }
    entries["tipo"] = entries["tipo"].map(names)
    fig = px.bar(entries, x="mes", y="chamados", color="tipo", barmode="group", labels={"mes": "Mês", "chamados": "Chamados", "tipo": "Tipo"})
    st.plotly_chart(fig, use_container_width=True)

render_selo(COORTE_DO_PERIODO, len(open_cohort) + len(closed_cohort))
with st.expander("Detalhamento de chamados", expanded=False):
    detail_tickets = {ticket.ticket_id: ticket for ticket in [*open_cohort, *closed_cohort]}
    detail = rh_ticket_details(list(detail_tickets.values()), custom_fields)
    if detail.empty:
        st.info("Nenhum chamado RH elegível para detalhamento.")
    else:
        detail = detail.rename(columns={
            "protocolo": "Protocolo", "assunto": "Assunto", "categoria": "Categoria",
            "tecnico": "Técnico", "departamento": "Departamento", "situacao": "Situação",
            "status": "Status", "abertura": "Abertura", "fechamento": "Fechamento",
        })
        st.dataframe(detail, use_container_width=True, hide_index=True)
