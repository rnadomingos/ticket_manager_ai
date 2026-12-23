import os
from dataclasses import replace
from datetime import date

import plotly.express as px
import streamlit as st

from components.escopo import COORTE_DO_PERIODO, POPULACAO_OPERACIONAL, render_selo, render_selos
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from database.repository import Repository
from services.indicadores import (
    purchase_distribution,
    purchase_aging_distribution,
    purchase_phase,
    purchase_phase_timing,
    purchase_summary,
    purchase_cohort,
    ticket_age_days,
    translate_priority,
)


st.set_page_config(page_title="Compras", page_icon="CP", layout="wide")
st.title("Compras")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
# Blueprint 16: filtros globais persistentes no topo; a coorte de compras da
# Sprint 9 (Blueprint 15) continua derivada do período selecionado, com a
# carga ampla (1900-2100) preservada para não mudar a semântica da página.
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date
wide_filters = replace(filters, start_date=date(1900, 1, 1), end_date=date(2100, 12, 31))
reference = date.today()
loaded = load_tickets_cached(repository, wide_filters)
open_purchase = purchase_cohort(loaded, start_date, end_date)
closed_purchase = purchase_cohort(loaded, start_date, end_date, include_closed=True)
purchase_tickets = [*open_purchase, *closed_purchase]
exibir_contador(len(purchase_tickets), len(open_purchase))
render_selos(
    (COORTE_DO_PERIODO, len(open_purchase)),
    (POPULACAO_OPERACIONAL, len(purchase_tickets)),
)
summary = purchase_summary(open_purchase, reference)

columns = st.columns(5)
columns[0].metric("Compras abertas", summary["compras_abertas"])
columns[1].metric("Compras vencidas", summary["compras_vencidas"])
columns[2].metric("Age médio", f"{summary['age_medio']:.1f} dias" if summary["age_medio"] is not None else "Indisponível")
columns[3].metric("Tempo médio por fase", f"{summary['tempo_medio_fase']:.1f} dias" if summary["tempo_medio_fase"] is not None else "Indisponível")
columns[4].metric("Sem atualização há 7+ dias", summary["sem_atualizacao_7d"])

if summary["compras_sem_prazo"]:
    st.caption(f"Compras sem prazo registrado: {summary['compras_sem_prazo']}.")
if summary["dados_insuficientes_fase"]:
    st.caption(f"Chamados sem dados suficientes para tempo por fase: {summary['dados_insuficientes_fase']}.")

st.subheader("Kanban executivo por fase atual")
render_selo(COORTE_DO_PERIODO, len(open_purchase))
phases = purchase_distribution(open_purchase)
if not phases:
    estado_vazio("compras_abertas", "Nenhuma compra aberta neste recorte.")
else:
    fig = px.bar(
        x=list(phases.keys()),
        y=list(phases.values()),
        title="Distribuição atual das compras",
        text=list(phases.values()),
    )
    fig.update_layout(xaxis_title="Fase/status", yaxis_title="Chamados")
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Funil de compras")
    render_selo(COORTE_DO_PERIODO, len(open_purchase))
    funnel_names = ["Cotação", "Pool de Compras", "Wise / Solicitação de Compra", "Compra Efetivada", "Recebido", "Entrega"]
    funnel_counts = {name: sum(purchase_phase(ticket) == name for ticket in open_purchase) for name in funnel_names}
    if not any(funnel_counts.values()):
        st.info("Não há compras nas fases do funil no período selecionado.")
    else:
        fig = px.funnel(x=list(funnel_counts.values()), y=list(funnel_counts.keys()), text=list(funnel_counts.values()))
        fig.update_layout(yaxis_title=None)
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Aging das compras")
    render_selo(COORTE_DO_PERIODO, len(open_purchase))
    aging = purchase_aging_distribution(open_purchase, reference)
    if aging.empty:
        st.info("Não há dados de abertura suficientes para aging.")
    else:
        fig = px.bar(aging, x="faixa", y="chamados", text="chamados")
        fig.update_layout(xaxis_title="Faixa", yaxis_title="Chamados")
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Tempo por fase atual")
render_selo(COORTE_DO_PERIODO, len(open_purchase))
phase_timing = purchase_phase_timing(open_purchase, reference)
if phase_timing.empty:
    st.info("Não há dados suficientes de status_aplicado_em para tempo por fase.")
else:
    fig = px.bar(phase_timing, x="fase", y="tempo_medio", text="tempo_medio", labels={"tempo_medio": "Tempo médio em dias", "fase": "Fase"})
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(phase_timing.rename(columns={"fase": "Fase", "chamados": "Chamados", "tempo_medio": "Tempo médio", "tempo_mediano": "Mediana", "tempo_maximo": "Máximo"}), use_container_width=True, hide_index=True)

st.subheader("Chamados de compra")
render_selo(POPULACAO_OPERACIONAL, len(purchase_tickets))
if not purchase_tickets:
    estado_vazio("compras", "Nenhuma compra neste recorte.")
else:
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
        "Age (dias)": ticket_age_days(ticket, reference) if ticket.data_fechamento is None else "",
    } for ticket in sorted(purchase_tickets, key=lambda item: ticket_age_days(item, reference) or -1, reverse=True)]
    st.dataframe(table, use_container_width=True, hide_index=True)
