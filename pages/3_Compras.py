import os
from datetime import date, timedelta

import plotly.express as px
import streamlit as st

from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    is_purchase_ticket,
    load_filter_options,
    load_tickets,
    purchase_distribution,
    purchase_phase,
    ticket_age_days,
    translate_priority,
    without_recent_update,
)


st.set_page_config(page_title="Compras", page_icon="CP", layout="wide")
st.title("Compras")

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
priorities = st.sidebar.multiselect("Prioridade", sorted(set(options["prioridades"]), key=str.casefold))
include_closed = st.sidebar.checkbox("Incluir chamados fechados", value=False)

filters = DashboardFilters(
    start_date=start_date,
    end_date=end_date,
    tecnicos=tecnicos,
    categorias=categorias,
    situacoes=situacoes,
    statuses=statuses,
    prioridades=priorities,
)

purchase_tickets = [
    ticket
    for ticket in load_tickets(repository, filters)
    if is_purchase_ticket(ticket)
    and (include_closed or ticket.data_fechamento is None)
]

open_purchase = [ticket for ticket in purchase_tickets if ticket.data_fechamento is None]
closed_purchase = [ticket for ticket in purchase_tickets if ticket.data_fechamento is not None]
ages = [age for ticket in open_purchase if (age := ticket_age_days(ticket, date.today())) is not None]
average_age = sum(ages) / len(ages) if ages else None
overdue = sum(ticket.prazo is not None and ticket.prazo.date() < date.today() for ticket in open_purchase)

columns = st.columns(5)
columns[0].metric("Compras abertas", len(open_purchase))
columns[1].metric("Compras fechadas no período", len(closed_purchase))
columns[2].metric("Age médio", f"{average_age:.1f} dias" if average_age is not None else "Indisponível")
columns[3].metric("Prazo vencido", overdue)
columns[4].metric("Sem atualização há 7+ dias", without_recent_update(open_purchase, date.today(), 7))

if not purchase_tickets:
    st.info("Nenhuma chamada de compra encontrada para os filtros selecionados.")
else:
    phases = purchase_distribution(purchase_tickets)
    left, right = st.columns([1.1, 1.9])

    with left:
        fig = px.bar(
            x=list(phases.values()),
            y=list(phases.keys()),
            orientation="h",
            title="Compras por status atual",
        )
        fig.update_layout(xaxis_title="Chamados", yaxis_title="Fase/status")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        phase_ages = {}
        for ticket in open_purchase:
            phase = purchase_phase(ticket)
            age = ticket_age_days(ticket, date.today())
            if age is not None:
                values = phase_ages.setdefault(phase, [])
                values.append(age)
        phase_average = {
            phase: sum(values) / len(values)
            for phase, values in phase_ages.items()
        }
        fig = px.bar(
            x=list(phase_average.keys()),
            y=list(phase_average.values()),
            title="Age médio por fase atual",
        )
        fig.update_layout(xaxis_title="Fase/status", yaxis_title="Age médio em dias")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Chamados de compra")
    table = [{
        "Protocolo": ticket.protocol or "",
        "Assunto": ticket.assunto or "",
        "Categoria": ticket.categoria_nome or "",
        "Departamento": ticket.departamento_nome or "",
        "Técnico": ticket.tecnico_nome or "",
        "Prioridade": translate_priority(ticket.prioridade),
        "Situação": ticket.situacao_nome or "",
        "Status atual": ticket.status_nome or "Status não informado",
        "Fase": purchase_phase(ticket),
        "Abertura": ticket.data_abertura,
        "Prazo": ticket.prazo,
        "Última atualização": ticket.ultima_atualizacao,
        "Fechamento": ticket.data_fechamento,
        "Age (dias)": ticket_age_days(ticket, date.today()) if ticket.data_fechamento is None else "",
    } for ticket in sorted(purchase_tickets, key=lambda item: ticket_age_days(item, date.today()) or -1, reverse=True)]
    st.dataframe(table, use_container_width=True, hide_index=True)
