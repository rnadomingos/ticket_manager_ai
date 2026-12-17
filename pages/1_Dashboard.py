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
    backlog_by_month,
    category_status_heatmap,
    critical_backlog_count,
    department_protocol_distribution,
    executive_entity_counts,
    executive_aging_summary,
    health_score,
    opened_closed_by_month,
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

technicians = list(options["tecnicos"])
if "Sem técnico" not in technicians:
    technicians.append("Sem técnico")
tecnicos = st.sidebar.multiselect("Técnico", technicians, default=options["tecnicos_ativos"])
categorias = st.sidebar.multiselect("Categoria", options["categorias"])
prioridades = st.sidebar.multiselect("Prioridade", sorted(set(options["prioridades"]), key=str.casefold))
situacoes = st.sidebar.multiselect("Situação", options["situacoes"])
statuses = st.sidebar.multiselect("Status", options["status"])

filters = DashboardFilters(
    start_date=start_date,
    end_date=end_date,
    tecnicos=tecnicos,
    categorias=categorias,
    prioridades=prioridades,
    situacoes=situacoes,
    statuses=statuses,
)
tickets = load_tickets(repository, filters)
summary = kpi_summary(tickets)
executive_aging = executive_aging_summary(tickets, date.today())
health = health_score(tickets, date.today())

state_colors = {
    "Excelente": "#2E7D32",
    "Boa": "#66A182",
    "Atenção": "#F9A825",
    "Crítica": "#C62828",
    "Dados insuficientes": "#757575",
}
health_state = health["estado"] or "Dados insuficientes"
left, right = st.columns([1, 3])
with left:
    st.markdown(
        f"""
        <div style="border-left: 8px solid {state_colors[health_state]}; padding: 12px 16px;">
            <div style="font-size: 0.9rem;">Health Score</div>
            <div style="font-size: 1.8rem; font-weight: 600;">{health_state}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        f"Backlog >90: {health['backlog_90']} | Backlog >180: {health['backlog_180']}"
        + (f" | Satisfação: {health['satisfacao']}" if health["satisfacao"] else " | Satisfação: Indisponível")
    )

with right:
    rate = f"{summary['taxa_resolucao']:.1f}%" if summary["taxa_resolucao"] is not None else "Indisponível"
    satisfaction = f"{summary['satisfacao']:.1f}" if summary["satisfacao"] is not None else "Indisponível"
    cards = st.columns(4)
    cards[0].metric("Backlog Total", summary["backlog"], help="Chamados sem data de fechamento")
    cards[1].metric("Chamados Fechados", summary["resolvidos"], help="Fechamentos dentro do período selecionado")
    cards[2].metric("Taxa de Resolução", rate, help="Chamados fechados divididos por fechados + backlog atual no conjunto filtrado")
    cards[3].metric("Satisfação Média", satisfaction, help="Média das avaliações dos chamados fechados no período")

cards = st.columns(4)
cards[0].metric("Backlog >30 dias", executive_aging["backlog_30"])
cards[1].metric("Backlog >90 dias", executive_aging["backlog_90"])
cards[2].metric("Backlog >180 dias", executive_aging["backlog_180"])
cards[3].metric("Backlog Crítico", critical_backlog_count(tickets, date.today()), help="Prioridade crítica, prazo vencido ou idade acima de 180 dias")

if not tickets:
    st.info("Nenhum chamado encontrado para os filtros selecionados.")
else:
    left, right = st.columns(2)
    with left:
        monthly_backlog = backlog_by_month(tickets, start_date, end_date)
        fig = go.Figure(go.Scatter(
            x=monthly_backlog["mes"],
            y=monthly_backlog["backlog"],
            mode="lines+markers",
            fill="tozeroy",
            name="Backlog",
        ))
        fig.update_layout(title="Backlog ao fim de cada mês", xaxis_title="Mês", yaxis_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        monthly_events = opened_closed_by_month(tickets, start_date, end_date)
        fig = go.Figure()
        fig.add_bar(x=monthly_events["mes"], y=monthly_events["abertos"], name="Abertos")
        fig.add_bar(x=monthly_events["mes"], y=monthly_events["fechados"], name="Fechados")
        fig.update_layout(title="Abertos x Fechados", barmode="group", xaxis_title="Mês", yaxis_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

    heatmap = category_status_heatmap(tickets)
    fig = px.imshow(
        heatmap,
        labels={"x": "Status", "y": "Categoria", "color": "Chamados"},
        text_auto=True,
        aspect="auto",
        color_continuous_scale="Blues",
    )
    fig.update_layout(title="Chamados abertos por Categoria x Status")
    st.plotly_chart(fig, use_container_width=True)


category_counts = category_distribution(tickets)
department_counts = department_protocol_distribution(tickets)
entity_counts = executive_entity_counts(tickets)

category_panel, department_panel = st.columns([2, 1])
with category_panel:
    st.markdown("#### Chamados por Categoria")
    if category_counts:
        fig = px.treemap(
            names=list(category_counts.keys()),
            parents=[""] * len(category_counts),
            values=list(category_counts.values()),
            color_discrete_sequence=px.colors.qualitative.Set3,
        )
        fig.update_traces(
            textinfo="label+value",
            hovertemplate="%{label}<br>Chamados: %{value}<extra></extra>",
        )
        fig.update_layout(height=390, margin={"l": 8, "r": 8, "t": 8, "b": 8})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem chamados para exibir por categoria.")

with department_panel:
    st.markdown("#### Departamento por Protocolo")
    if department_counts:
        fig = px.pie(
            names=list(department_counts.keys()),
            values=list(department_counts.values()),
            hole=0.5,
            color_discrete_sequence=px.colors.qualitative.Pastel,
        )
        fig.update_traces(
            textposition="inside",
            textinfo="label+percent",
            hovertemplate="%{label}<br>Protocolos: %{value}<extra></extra>",
        )
        fig.update_layout(
            height=270,
            showlegend=False,
            margin={"l": 8, "r": 8, "t": 8, "b": 8},
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sem protocolos para exibir por departamento.")

    entity_labels = ("Protocolo", "Cliente", "Categoria", "Departamento")
    for row_start in (0, 2):
        count_columns = st.columns(2)
        for column, label in zip(count_columns, entity_labels[row_start:row_start + 2]):
            value = entity_counts[label]
            display_value = f"{value / 1000:.1f}".replace(".", ",") + " mil" if value >= 1000 else f"{value:,}".replace(",", ".")
            with column:
                st.markdown(
                    f"""
                    <div style="background: #FCE4EC; color: #3E2430; border-radius: 8px;
                                padding: 12px; min-height: 84px; margin-bottom: 12px;
                                box-sizing: border-box;">
                        <div style="font-size: 0.85rem;">{label}</div>
                        <div style="font-size: 1.45rem; font-weight: 600;">{display_value}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

if tickets:
    with st.expander("Chamados detalhados", expanded=False):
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
