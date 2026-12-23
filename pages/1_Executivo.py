import os
from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.escopo import (
    BACKLOG_ATUAL,
    COORTE_DO_PERIODO,
    POPULACAO_OPERACIONAL,
    count_backlog,
    count_coorte,
    render_selo,
    render_selos,
)
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from components.formatacao import percentual
from database.repository import Repository
from services.indicadores import (
    backlog_by_day,
    category_distribution,
    evolution_by_day,
    kpi_summary,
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


st.set_page_config(page_title="Executivo", page_icon="TM", layout="wide")
st.title("Executivo")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date
tickets = load_tickets_cached(repository, filters)
exibir_contador(len(tickets), count_backlog(tickets))
if not tickets:
    estado_vazio("executivo")
    st.stop()

summary = kpi_summary(tickets)
executive_aging = executive_aging_summary(tickets, date.today())
health = health_score(tickets, date.today())

render_selos(
    (BACKLOG_ATUAL, count_backlog(tickets)),
    (COORTE_DO_PERIODO, count_coorte(tickets, start_date, end_date)),
)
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
    rate = percentual(summary["taxa_resolucao"])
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

left, right = st.columns(2)
with left:
    render_selo(BACKLOG_ATUAL, count_backlog(tickets))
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
    render_selo(COORTE_DO_PERIODO, count_coorte(tickets, start_date, end_date))
    monthly_events = opened_closed_by_month(tickets, start_date, end_date)
    fig = go.Figure()
    fig.add_bar(x=monthly_events["mes"], y=monthly_events["abertos"], name="Abertos")
    fig.add_bar(x=monthly_events["mes"], y=monthly_events["fechados"], name="Fechados")
    fig.update_layout(title="Abertos x Fechados", barmode="group", xaxis_title="Mês", yaxis_title="Chamados")
    st.plotly_chart(fig, use_container_width=True)

render_selo(BACKLOG_ATUAL, count_backlog(tickets))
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
    render_selo(POPULACAO_OPERACIONAL, len(tickets))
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
    render_selo(POPULACAO_OPERACIONAL, len(tickets))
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
    render_selo(POPULACAO_OPERACIONAL, len(tickets))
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
