"""Selo de escopo + N (Blueprint 16, seções 5 e 8).

Existem exatamente três escopos nomeados — Coorte do período, Backlog atual e
Histórico — além da população operacional do período retornada por
``load_tickets``. Nenhum KPI, gráfico ou tabela exibe número sem declarar de
qual conjunto ele deriva e qual é o N do recorte.
"""

from __future__ import annotations

from datetime import date
from typing import Iterable

import streamlit as st

from components.formatacao import numero
from database.models import Ticket

COORTE_DO_PERIODO = "Coorte do período"
BACKLOG_ATUAL = "Backlog atual"
HISTORICO = "Histórico"
POPULACAO_OPERACIONAL = "População operacional do período"

_SITUACOES_TERMINAIS = {"finalizada", "finalizado", "cancelada", "cancelado"}


def selo_texto(escopo: str, n: int) -> str:
    """Texto do selo, ex.: 'Backlog atual · N=348'."""
    return f"{escopo} · N={numero(n)}"


def render_selo(escopo: str, n: int) -> None:
    """Exibe o selo de escopo junto ao título do componente."""
    st.caption(selo_texto(escopo, n))


def render_selos(*selos: tuple[str, int]) -> None:
    """Exibe vários selos numa linha, para fileiras de KPIs de escopos distintos."""
    st.caption("  |  ".join(selo_texto(escopo, n) for escopo, n in selos))


def _situacao_terminal(ticket: Ticket) -> bool:
    return (ticket.situacao_nome or "").strip().casefold() in _SITUACOES_TERMINAIS


def is_backlog(ticket: Ticket) -> bool:
    """Backlog atual: aberto agora, independente do período (seção 5)."""
    return ticket.data_fechamento is None and not _situacao_terminal(ticket)


def count_backlog(tickets: Iterable[Ticket]) -> int:
    return sum(1 for ticket in tickets if is_backlog(ticket))


def count_coorte(tickets: Iterable[Ticket], start: date, end: date) -> int:
    """Coorte do período: abertura dentro do período filtrado (seção 5)."""
    return sum(
        1
        for ticket in tickets
        if ticket.data_abertura is not None and start <= ticket.data_abertura.date() <= end
    )


def ocultar_botoes_streamlit() -> None:
    """Oculta Deploy/menu padrão do Streamlit em uso operacional (seção 9)."""
    st.markdown(
        """
        <style>
        [data-testid="stToolbar"] { display: none !important; }
        .stDeployButton { display: none !important; }
        #MainMenu { visibility: hidden !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
