import os
from dataclasses import replace
from datetime import date

import plotly.express as px
import streamlit as st

from components.escopo import COORTE_DO_PERIODO, count_backlog, render_selo
from components.filtros import barra_filtros_globais, estado_vazio, exibir_contador, load_tickets_cached
from components.formatacao import dias as formatar_dias, percentual
from database.repository import Repository
from services.indicadores import (
    BOTTLENECK_CLASSES,
    bottleneck_cohort,
    bottleneck_distribution,
    bottleneck_ranking,
    bottleneck_status_timing,
    bottleneck_summary,
    bottleneck_ticket_details,
)


st.set_page_config(page_title="Gargalos", page_icon="TM", layout="wide")
st.title("Gargalos")
st.caption("Chamados abertos na data de referência, agrupados pela data de abertura selecionada.")

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
filters = barra_filtros_globais(repository)
start_date, end_date = filters.start_date, filters.end_date
st.caption("Filtros desta visão:")
selected_classes = st.multiselect("Status crítico", list(BOTTLENECK_CLASSES))

all_time_filters = replace(filters, start_date=date(1900, 1, 1), end_date=date(2100, 12, 31))
today = date.today()
tickets = bottleneck_cohort(
    load_tickets_cached(repository, all_time_filters), start_date, end_date, today, selected_classes
)
exibir_contador(len(tickets), count_backlog(tickets))
if not tickets:
    estado_vazio("gargalos")
    st.stop()

summary = bottleneck_summary(tickets, today)
timing = bottleneck_status_timing(tickets, today)
distribution = bottleneck_distribution(tickets)
ranking = bottleneck_ranking(tickets, today)


def percent(value: float | None) -> str:
    return percentual(value)


def days(value: float | None) -> str:
    return formatar_dias(value)


render_selo(COORTE_DO_PERIODO, len(tickets))
cards = st.columns(4)
cards[0].metric("Índice de Gargalo", percent(summary["indice_gargalo"]))
cards[1].metric("Tempo médio em status crítico", days(summary["tempo_medio_status"]))
cards[2].metric("Sem atualização", summary["sem_atualizacao"])
cards[3].metric("Parados há mais de 15 dias", summary["parados_mais_15_dias"])
st.caption(
    f"Coorte elegível: {summary['tickets_elegiveis']} chamados abertos; "
    f"{summary['tickets_criticos']} em status crítico. Datas futuras ou ausentes não entram nos tempos."
)

st.subheader("Funil operacional")
render_selo(COORTE_DO_PERIODO, len(tickets))
if not any(distribution.values()):
    st.info("Não há chamados em status crítico para o período e filtros selecionados.")
else:
    funnel = {"status": list(BOTTLENECK_CLASSES), "chamados": [distribution[name] for name in BOTTLENECK_CLASSES]}
    figure = px.bar(
        funnel, x="chamados", y="status", orientation="h", text="chamados",
        category_orders={"status": list(reversed(BOTTLENECK_CLASSES))},
        labels={"chamados": "Chamados abertos", "status": "Status crítico"},
    )
    figure.update_traces(textposition="outside", hovertemplate="%{y}: %{x} chamados<extra></extra>")
    figure.update_layout(showlegend=False, yaxis_title=None, xaxis_rangemode="tozero")
    st.plotly_chart(figure, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Tempo por status crítico")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    measured = timing[timing["tempo_medio_dias"].notna()]
    if measured.empty:
        st.info("Sem datas válidas de aplicação de status para calcular o tempo.")
    else:
        figure = px.bar(
            measured, x="tempo_medio_dias", y="status", orientation="h",
            custom_data=["com_tempo", "datas_ausentes", "tempo_mediano_dias", "tempo_maximo_dias"],
            labels={"tempo_medio_dias": "Média (dias)", "status": "Status crítico"},
            category_orders={"status": list(reversed(BOTTLENECK_CLASSES))},
        )
        figure.update_traces(
            hovertemplate=("%{y}<br>Média: %{x:.1f} dias<br>Considerados: %{customdata[0]}"
                           "<br>Data ausente/futura: %{customdata[1]}<br>Mediana: %{customdata[2]} dias"
                           "<br>Máximo: %{customdata[3]} dias<extra></extra>"),
        )
        figure.update_layout(showlegend=False, yaxis_title=None)
        st.plotly_chart(figure, use_container_width=True)
    timing_display = timing.rename(columns={
        "status": "Status crítico", "chamados": "Chamados", "com_tempo": "Com tempo válido",
        "datas_ausentes": "Data ausente/futura", "tempo_medio_dias": "Média (dias)",
        "tempo_mediano_dias": "Mediana (dias)", "tempo_maximo_dias": "Máximo (dias)",
    })
    st.dataframe(timing_display, use_container_width=True, hide_index=True)

with right:
    st.subheader("Ranking de gargalos")
    render_selo(COORTE_DO_PERIODO, len(tickets))
    ranking_display = ranking.rename(columns={
        "status": "Status crítico", "chamados": "Chamados", "indice_coorte": "Índice na coorte (%)",
        "tempo_medio_dias": "Tempo médio (dias)", "parados_mais_15_dias": "Parados >15 dias",
    })
    if ranking.empty or not ranking["chamados"].gt(0).any():
        st.info("Sem status crítico para classificar no ranking.")
    else:
        st.dataframe(ranking_display, use_container_width=True, hide_index=True)

render_selo(COORTE_DO_PERIODO, len(tickets))
with st.expander("Detalhamento de chamados", expanded=False):
    detail = bottleneck_ticket_details(tickets, today)
    if detail.empty:
        st.info("Nenhum chamado elegível para detalhamento.")
    else:
        detail_classes = ["Todos os status", *BOTTLENECK_CLASSES, "Outros status", "Sem status"]
        selected_detail = st.selectbox("Status para detalhar", detail_classes)
        if selected_detail == "Outros status":
            detail = detail[detail["classe_critica"] == "Outros status"]
        elif selected_detail == "Sem status":
            detail = detail[detail["status"] == "Sem status"]
        elif selected_detail != "Todos os status":
            detail = detail[detail["classe_critica"] == selected_detail]
        detail = detail.rename(columns={
            "protocolo": "Protocolo", "assunto": "Assunto", "tecnico": "Técnico",
            "categoria": "Categoria", "situacao": "Situação", "status": "Status",
            "classe_critica": "Classe crítica", "abertura": "Abertura",
            "ultima_atualizacao": "Última atualização", "tempo_em_status_dias": "Tempo em status (dias)",
            "sem_atualizacao": "Sem atualização", "parado_mais_15_dias": "Parado >15 dias",
        }).drop(columns="Classe crítica")
        st.dataframe(detail, use_container_width=True, hide_index=True)

