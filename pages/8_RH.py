import os
from datetime import date, timedelta

import plotly.express as px
import streamlit as st
from sqlalchemy import select

from database.models import TicketCustomFieldValue
from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    RH_CATEGORIES,
    load_filter_options,
    load_tickets,
    rh_closed_cohort,
    rh_cohort,
    rh_monthly_timeline,
    rh_pending_accesses,
    rh_pending_equipment,
    rh_summary,
    rh_ticket_details,
)


st.set_page_config(page_title="Dashboard RH", page_icon="TM", layout="wide")
st.title("Dashboard RH")
st.caption("Coorte por data de abertura; fechamentos contabilizados pela data de fechamento. Não há percentual de SLA aprovado.")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
options = load_filter_options(repository)
st.sidebar.header("Filtros")
period = st.sidebar.date_input("Período", value=(date.today() - timedelta(days=29), date.today()))
if isinstance(period, tuple) and len(period) == 2:
    start_date, end_date = period
else:
    start_date, end_date = date.today() - timedelta(days=29), date.today()

technicians = [*options["tecnicos"]]
if "Sem técnico" not in technicians:
    technicians.append("Sem técnico")
filters = DashboardFilters(
    start_date=start_date,
    end_date=end_date,
    tecnicos=st.sidebar.multiselect("Técnico", technicians, default=options["tecnicos_ativos"]),
    categorias=st.sidebar.multiselect("Categoria RH", RH_CATEGORIES, default=list(RH_CATEGORIES)),
    prioridades=st.sidebar.multiselect("Prioridade", sorted(set(options["prioridades"]), key=str.casefold)),
    situacoes=st.sidebar.multiselect("Situação", options["situacoes"]),
    statuses=st.sidebar.multiselect("Status", options["status"]),
)

all_time_filters = DashboardFilters(
    start_date=date(1900, 1, 1),
    end_date=date(2100, 12, 31),
    tecnicos=filters.tecnicos,
    categorias=filters.categorias,
    prioridades=filters.prioridades,
    situacoes=filters.situacoes,
    statuses=filters.statuses,
)
loaded_tickets = load_tickets(repository, all_time_filters)
open_cohort = rh_cohort(loaded_tickets, start_date, end_date)
closed_cohort = rh_closed_cohort(loaded_tickets, start_date, end_date)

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
    return f"{value:.1f} dias" if value is not None else "Indisponível"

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
