import os
from datetime import date, timedelta

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    aging_category_technician_heatmap,
    aging_dashboard_distribution,
    aging_dashboard_summary,
    aging_ranking,
    aging_stacked_by_technician,
    load_filter_options,
    load_tickets,
    translate_priority,
)


st.set_page_config(page_title="Dashboard Aging", page_icon="TM", layout="wide")
st.title("Dashboard Aging")
st.caption("Envelhecimento atual do backlog aberto; idade calculada em dias corridos até hoje.")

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

technicians = [*options["tecnicos"]]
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
reference = date.today()
tickets = load_tickets(repository, filters)
summary = aging_dashboard_summary(tickets, reference)
distribution = aging_dashboard_distribution(tickets, reference)

def display_days(value: float | int | None, decimals: int = 0) -> str:
    if value is None:
        return "Indisponível"
    return f"{value:.{decimals}f} dias"


cards = st.columns(4)
cards[0].metric("Aging médio", display_days(summary["aging_medio"], 1))
cards[1].metric("Aging máximo", display_days(summary["aging_maximo"]))
cards[2].metric("Alerta amarelo (91–180 dias)", summary["alerta_amarelo"])
cards[3].metric("Alerta vermelho (>180 dias)", summary["alerta_vermelho"])

st.subheader("Distribuição do backlog por faixa")
distribution_frame = {
    "Faixa": list(distribution),
    "Chamados": list(distribution.values()),
    "Gravidade": ["Normal", "Normal", "Normal", "Normal", "Atenção", "Crítica"],
}
fig = px.bar(
    distribution_frame,
    x="Faixa",
    y="Chamados",
    color="Gravidade",
    category_orders={"Faixa": list(distribution), "Gravidade": ["Normal", "Atenção", "Crítica"]},
    color_discrete_map={"Normal": "#4C78A8", "Atenção": "#F9A825", "Crítica": "#C62828"},
)
fig.update_layout(showlegend=False, xaxis_title="Faixa de idade", yaxis_title="Chamados")
st.plotly_chart(fig, use_container_width=True)

stacked = aging_stacked_by_technician(tickets, reference)
heatmap = aging_category_technician_heatmap(tickets, reference)
critical_heatmap = aging_category_technician_heatmap(tickets, reference, minimum_age=180)

left, right = st.columns(2)
with left:
    st.subheader("Aging por técnico")
    if stacked.empty:
        st.info("Nenhum chamado aberto com data de abertura para os filtros selecionados.")
    else:
        bucket_columns = [column for column in stacked.columns if column not in {"tecnico", "aging_medio"}]
        fig = px.bar(
            stacked,
            x="tecnico",
            y=bucket_columns,
            barmode="stack",
            category_orders={"tecnico": stacked["tecnico"].tolist()},
            color_discrete_sequence=["#4C78A8", "#72B7B2", "#54A24B", "#B279A2", "#F9A825", "#C62828"],
        )
        fig.update_layout(xaxis_title="Técnico", yaxis_title="Chamados", legend_title="Faixa")
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Chamados acima de 90 dias por categoria e técnico")
    if heatmap.empty:
        st.info("Nenhum chamado acima de 90 dias para os filtros selecionados.")
    else:
        critical_values = critical_heatmap.reindex(index=heatmap.index, columns=heatmap.columns, fill_value=0)
        fig = go.Figure(
            go.Heatmap(
                z=heatmap.values,
                x=heatmap.columns.tolist(),
                y=heatmap.index.tolist(),
                customdata=critical_values.values,
                colorscale="YlOrRd",
                hovertemplate=(
                    "Categoria: %{y}<br>Técnico: %{x}<br>Acima de 90 dias: %{z}"
                    "<br>Acima de 180 dias: %{customdata}<extra></extra>"
                ),
            )
        )
        fig.update_layout(xaxis_title="Técnico", yaxis_title="Categoria", coloraxis_colorbar_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Ranking de chamados antigos")
ranking = aging_ranking(tickets, reference)
if not ranking:
    st.info("Nenhum chamado aberto com data de abertura para os filtros selecionados.")
else:
    rows = []
    for ticket, age in ranking:
        severity = "Vermelho (>180 dias)" if age > 180 else "Amarelo (91–180 dias)" if age > 90 else "Sem alerta"
        rows.append({
            "Alerta": severity,
            "Protocolo": ticket.protocol or "",
            "Assunto": ticket.assunto or "",
            "Cliente": ticket.cliente_nome or "",
            "Categoria": ticket.categoria_nome or "Sem categoria",
            "Técnico": ticket.tecnico_nome or "Sem técnico",
            "Prioridade": translate_priority(ticket.prioridade),
            "Situação": ticket.situacao_nome or "",
            "Status": ticket.status_nome or "",
            "Abertura": ticket.data_abertura,
            "Idade (dias)": age,
            "Última atualização": ticket.ultima_atualizacao,
            "Prazo": ticket.prazo,
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
