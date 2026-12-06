import os
from datetime import date, timedelta

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    backlog_by_day,
    category_distribution,
    evolution_by_day,
    kpi_summary,
    load_filter_options,
    load_tickets,
    priority_distribution,
    translate_priority,
    aging_distribution,
    aging_summary,
    without_recent_update,
    ticket_age_days,
)


st.set_page_config(page_title="Dashboard Executivo", page_icon="TM", layout="wide")
st.title("Dashboard Executivo")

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

tecnico = st.sidebar.selectbox("Técnico", ["Todos", *options["tecnicos"]])
categoria = st.sidebar.selectbox("Categoria", ["Todas", *options["categorias"]])
prioridade = st.sidebar.selectbox("Prioridade", ["Todas", *sorted(set(options["prioridades"]), key=str.casefold)])
situacao = st.sidebar.selectbox("Situação", ["Todas", *options["situacoes"]])
status = st.sidebar.selectbox("Status", ["Todos", *options["status"]])

filters = DashboardFilters(
    start_date=start_date,
    end_date=end_date,
    tecnico=tecnico,
    categoria=categoria,
    prioridade=prioridade,
    situacao_status="Todas",
    situacao=situacao,
    status=status,
)
tickets = load_tickets(repository, filters)
summary = kpi_summary(tickets)

protocols = {ticket.protocol for ticket in tickets if ticket.protocol}
clients = {ticket.cliente_nome for ticket in tickets if ticket.cliente_nome}
categories = {ticket.categoria_nome for ticket in tickets if ticket.categoria_nome}
departments = {ticket.departamento_nome for ticket in tickets if ticket.departamento_nome}

columns = st.columns(4)
columns[0].metric("Chamados abertos", summary["abertos"])
columns[1].metric("Chamados resolvidos", summary["resolvidos"])
columns[2].metric("Backlog", summary["backlog"], help="Mesma regra dos chamados abertos neste período")
columns[3].metric("SLA com dados", sum(summary["sla"].values()) if summary["sla"] else 0)

columns = st.columns(4)
columns[0].metric("Protocolos", len(protocols))
columns[1].metric("Clientes", len(clients))
columns[2].metric("Categorias", len(categories))
columns[3].metric("Departamentos", len(departments))

aging = aging_summary(tickets, date.today())
columns = st.columns(4)
columns[0].metric("Age médio", f"{aging['idade_media']:.1f} dias" if aging["idade_media"] is not None else "Indisponível")
columns[1].metric("Mais de 30 dias", aging["abertos_30_dias"])
columns[2].metric("Mais de 60 dias", aging["abertos_60_dias"])
columns[3].metric("Sem atualização há 7+ dias", without_recent_update(tickets, date.today(), 7))

if not tickets:
    st.info("Nenhum chamado encontrado para os filtros selecionados.")
else:
    evolution = evolution_by_day(tickets, start_date, end_date)
    backlog = backlog_by_day(tickets, start_date, end_date)

    left, right = st.columns(2)
    with left:
        fig = px.line(evolution, x="data", y=["abertos", "resolvidos"], markers=True, title="Evolução de chamados")
        fig.update_layout(xaxis_title="Data", yaxis_title="Quantidade", legend_title="Série")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = go.Figure(go.Scatter(x=backlog["data"], y=backlog["backlog"], fill="tozeroy", name="Backlog"))
        fig.update_layout(title="Backlog diário", xaxis_title="Data", yaxis_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

    left, middle, right = st.columns(3)
    with left:
        categories = category_distribution(tickets)
        fig = px.treemap(names=list(categories.keys()), parents=[""] * len(categories), values=list(categories.values()), title="Chamados por Categoria")
        st.plotly_chart(fig, use_container_width=True)

    with middle:
        priorities = priority_distribution(tickets)
        fig = px.pie(names=list(priorities.keys()), values=list(priorities.values()), title="Chamados por prioridade", hole=0.45)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        department_counts = {}
        for ticket in tickets:
            department = ticket.departamento_nome.strip() if ticket.departamento_nome and ticket.departamento_nome.strip() else "Sem departamento"
            department_counts[department] = department_counts.get(department, 0) + 1
        fig = px.pie(names=list(department_counts.keys()), values=list(department_counts.values()), title="Departamento por Protocolo", hole=0.45)
        st.plotly_chart(fig, use_container_width=True)

    sla = summary["sla"]
    if sla:
        fig = px.bar(x=list(sla.keys()), y=list(sla.values()), title="Distribuição de SLA")
        fig.update_layout(xaxis_title="Status SLA", yaxis_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

    aging_buckets = aging_distribution(tickets, date.today())
    fig = px.bar(
        x=list(aging_buckets.values()),
        y=list(aging_buckets.keys()),
        orientation="h",
        title="Aging dos chamados abertos",
    )
    fig.update_layout(xaxis_title="Chamados", yaxis_title="Faixa de idade")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Chamados detalhados")
    table = [{
        "Protocolo": ticket.protocol or "",
        "Assunto": ticket.assunto or "",
        "Cliente": ticket.cliente_nome or "",
        "Categoria": ticket.categoria_nome or "",
        "Departamento": ticket.departamento_nome or "",
        "Prioridade": translate_priority(ticket.prioridade),
        "Situação": ticket.situacao_nome or "",
        "Status": ticket.status_nome or "",
        "Técnico": ticket.tecnico_nome or "",
        "Abertura": ticket.data_abertura,
        "Prazo": ticket.prazo,
        "Fechamento": ticket.data_fechamento,
        "Age (dias)": ticket_age_days(ticket, date.today()) if ticket.data_fechamento is None else "",
    } for ticket in tickets]
    st.dataframe(table, use_container_width=True, hide_index=True)
