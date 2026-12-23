"""Barra de filtros globais (Blueprint 16, seção 7).

Os filtros globais vivem no topo do conteúdo de todas as páginas analíticas,
persistem em ``st.session_state`` entre páginas e podem ser limpos em um
clique. Nenhuma página monta filtro global por conta própria; filtros
específicos de uma visão permanecem na página, rotulados
"Filtros desta visão:".

Chaves de estado (seção 7.2): ``f_periodo_inicio``, ``f_periodo_fim``,
``f_tecnicos``, ``f_categorias``, ``f_departamentos``, ``f_prioridades``,
``f_situacoes`` e ``f_status`` (etapas do fluxo), além de ``f_protocolo`` e
``f_periodo_preset``.

Cache (seção 8): opções e carga do recorte usam ``st.cache_data`` com chave
incluindo os filtros e o instante da última sincronização concluída, de modo
que uma sincronização nova invalida o cache.
"""

from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any, Mapping

import streamlit as st

from components.escopo import ocultar_botoes_streamlit
from components.formatacao import numero
from database.models import Ticket
from database.repository import Repository
from services.indicadores import (
    ETAPAS_FILTRO,
    SEM_TECNICO,
    DashboardFilters,
    load_filter_options,
    load_tickets,
)

PRESETS_PERIODO = ("7 dias", "30 dias", "90 dias", "Personalizado")
PRESET_PADRAO = "30 dias"
_DIAS_PRESET = {"7 dias": 7, "30 dias": 30, "90 dias": 90}

# Rótulos dos chips por dimensão de filtro.
_ROTULOS_CHIP = (
    ("f_tecnicos", "Técnico"),
    ("f_categorias", "Categoria"),
    ("f_departamentos", "Departamento"),
    ("f_prioridades", "Prioridade"),
    ("f_situacoes", "Situação"),
    ("f_status", "Etapa"),
)


# ---------------------------------------------------------------------------
# Estado padrão, presets, chips e limpar (funções puras, testáveis sem UI)
# ---------------------------------------------------------------------------

def periodo_preset(preset: str, hoje: date | None = None) -> tuple[date, date]:
    """Janela (início, fim) de um preset; 30 dias = hoje e os 29 anteriores."""
    fim = hoje or date.today()
    dias = _DIAS_PRESET.get(preset, 30)
    return fim - timedelta(days=dias - 1), fim


def estado_padrao(tecnicos_ativos: list[str], hoje: date | None = None) -> dict[str, Any]:
    """Estado inicial dos filtros globais: 30 dias e técnicos ativos (seção 7.1)."""
    inicio, fim = periodo_preset(PRESET_PADRAO, hoje)
    return {
        "f_periodo_preset": PRESET_PADRAO,
        "f_periodo_inicio": inicio,
        "f_periodo_fim": fim,
        "f_tecnicos": list(tecnicos_ativos),
        "f_categorias": [],
        "f_departamentos": [],
        "f_prioridades": [],
        "f_situacoes": [],
        "f_status": [],
        "f_protocolo": "",
    }


def chips_ativos(valores: Mapping[str, Any], padrao: Mapping[str, Any]) -> list[str]:
    """Chips dos filtros que diferem do padrão (seção 7.2)."""
    chips: list[str] = []
    inicio, fim = valores.get("f_periodo_inicio"), valores.get("f_periodo_fim")
    if (inicio, fim) != (padrao.get("f_periodo_inicio"), padrao.get("f_periodo_fim")):
        if inicio and fim:
            chips.append(f"Período: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
    for chave, rotulo in _ROTULOS_CHIP:
        selecionados = list(valores.get(chave) or [])
        if selecionados != list(padrao.get(chave) or []):
            if selecionados:
                chips.append(f"{rotulo}: {', '.join(selecionados)}")
            else:
                chips.append(f"{rotulo}: todos")
    protocolo = (valores.get("f_protocolo") or "").strip()
    if protocolo:
        chips.append(f"Protocolo: {protocolo}")
    return chips


def contador_texto(n_recorte: int, n_backlog: int | None = None) -> str:
    """Contador permanente do recorte (seção 7.2)."""
    texto = f"{numero(n_recorte)} chamados neste recorte"
    if n_backlog is not None:
        texto += f" · {numero(n_backlog)} no backlog atual"
    return texto


def _aplicar_estado(estado: Mapping[str, Any]) -> None:
    for chave, valor in estado.items():
        st.session_state[chave] = list(valor) if isinstance(valor, list) else valor
    st.session_state["f_periodo_input"] = (
        estado["f_periodo_inicio"],
        estado["f_periodo_fim"],
    )


def _limpar_filtros(tecnicos_ativos: tuple[str, ...]) -> None:
    """Callback do botão Limpar: restaura o padrão antes do rerun."""
    _aplicar_estado(estado_padrao(list(tecnicos_ativos)))


def _aplicar_preset() -> None:
    """Callback do preset: ajusta a janela do período."""
    preset = st.session_state.get("f_periodo_preset", PRESET_PADRAO)
    if preset in _DIAS_PRESET:
        inicio, fim = periodo_preset(preset)
        st.session_state["f_periodo_inicio"] = inicio
        st.session_state["f_periodo_fim"] = fim
        st.session_state["f_periodo_input"] = (inicio, fim)


# ---------------------------------------------------------------------------
# Cache com invalidação pela última sincronização concluída (seção 8)
# ---------------------------------------------------------------------------

def _database_path(repository: Repository) -> str:
    return str(repository.engine.url.database or "")


def _sync_key(repository: Repository) -> str:
    """Chave de invalidação: última sincronização concluída ou mtime do banco."""
    try:
        ultima = repository.last_successful_sync()
    except Exception:
        ultima = None
    if ultima is not None and ultima.concluida_em is not None:
        return f"sync:{ultima.id}:{ultima.concluida_em.isoformat()}"
    caminho = _database_path(repository)
    try:
        return f"mtime:{os.path.getmtime(caminho)}"
    except OSError:
        return "sem-sincronizacao"


@st.cache_data(show_spinner=False)
def _opcoes_cache(database_path: str, sync_key: str) -> dict[str, list[str]]:
    return load_filter_options(Repository(database_path))


def opcoes_filtro(repository: Repository) -> dict[str, list[str]]:
    """Opções dos filtros globais, com cache invalidado a cada sincronização."""
    return _opcoes_cache(_database_path(repository), _sync_key(repository))


def _filtros_chave(filters: DashboardFilters) -> tuple:
    def tupla(valores: list[str] | None) -> tuple[str, ...]:
        return tuple(sorted(valores or []))

    return (
        filters.start_date.isoformat(),
        filters.end_date.isoformat(),
        tupla(filters.tecnicos),
        tupla(filters.categorias),
        tupla(filters.departamentos),
        tupla(filters.prioridades),
        tupla(filters.situacoes),
        tupla(filters.statuses),
        tupla(filters.etapas),
        (filters.protocolo or "").strip(),
    )


_TICKET_COLUMNS = [column.name for column in Ticket.__table__.columns]


@st.cache_data(show_spinner=False)
def _tickets_cache(database_path: str, sync_key: str, chave: tuple) -> list[dict[str, Any]]:
    (
        inicio,
        fim,
        tecnicos,
        categorias,
        departamentos,
        prioridades,
        situacoes,
        statuses,
        etapas,
        protocolo,
    ) = chave
    filters = DashboardFilters(
        start_date=date.fromisoformat(inicio),
        end_date=date.fromisoformat(fim),
        tecnicos=list(tecnicos),
        categorias=list(categorias),
        departamentos=list(departamentos),
        prioridades=list(prioridades),
        situacoes=list(situacoes),
        statuses=list(statuses),
        etapas=list(etapas),
        protocolo=protocolo or None,
    )
    tickets = load_tickets(Repository(database_path), filters)
    # Serializa para dict: objetos ORM não são seguros para o cache_data.
    return [{nome: getattr(ticket, nome) for nome in _TICKET_COLUMNS} for ticket in tickets]


def load_tickets_cached(repository: Repository, filters: DashboardFilters) -> list[Ticket]:
    """População operacional do período com cache (seção 8).

    A chave inclui os filtros e a última sincronização concluída; uma
    sincronização nova muda a chave e o dado anterior não é servido.
    """
    rows = _tickets_cache(_database_path(repository), _sync_key(repository), _filtros_chave(filters))
    return [Ticket(**row) for row in rows]


# ---------------------------------------------------------------------------
# Barra global
# ---------------------------------------------------------------------------

def _sanitizar(chave: str, opcoes: list[str]) -> None:
    """Remove seleções que não existem mais nas opções (ex.: técnico removido)."""
    atuais = st.session_state.get(chave) or []
    validas = [valor for valor in atuais if valor in opcoes]
    if validas != list(atuais):
        st.session_state[chave] = validas


def barra_filtros_globais(repository: Repository) -> DashboardFilters:
    """Renderiza a barra global no topo do conteúdo e retorna os filtros.

    Persistência: o estado vive em ``st.session_state`` e sobrevive à troca
    de página. Seleção vazia significa todos os valores da dimensão.
    """
    ocultar_botoes_streamlit()
    options = opcoes_filtro(repository)
    tecnicos_ativos = list(options.get("tecnicos_ativos") or [])
    st.session_state["_tecnicos_ativos_padrao"] = tecnicos_ativos
    padrao = estado_padrao(tecnicos_ativos)

    for chave, valor in padrao.items():
        if chave not in st.session_state:
            st.session_state[chave] = list(valor) if isinstance(valor, list) else valor
    if "f_periodo_input" not in st.session_state:
        st.session_state["f_periodo_input"] = (
            st.session_state["f_periodo_inicio"],
            st.session_state["f_periodo_fim"],
        )

    tecnicos_opcoes = list(options.get("tecnicos") or [])
    if SEM_TECNICO not in tecnicos_opcoes:
        tecnicos_opcoes.append(SEM_TECNICO)
    prioridades_opcoes = sorted(set(options.get("prioridades") or []), key=str.casefold)
    _sanitizar("f_tecnicos", tecnicos_opcoes)
    _sanitizar("f_categorias", list(options.get("categorias") or []))
    _sanitizar("f_departamentos", list(options.get("departamentos") or []))
    _sanitizar("f_prioridades", prioridades_opcoes)
    _sanitizar("f_situacoes", list(options.get("situacoes") or []))
    _sanitizar("f_status", list(ETAPAS_FILTRO))

    with st.container(border=True):
        linha1 = st.columns([1.2, 2.2, 1.6, 1])
        with linha1[0]:
            st.selectbox(
                "Período",
                PRESETS_PERIODO,
                key="f_periodo_preset",
                on_change=_aplicar_preset,
            )
        with linha1[1]:
            periodo = st.date_input("Datas do período", key="f_periodo_input", format="DD/MM/YYYY")
        with linha1[2]:
            st.text_input("Buscar por protocolo", key="f_protocolo", placeholder="Protocolo")
        with linha1[3]:
            st.write("")
            st.button(
                "Limpar filtros",
                on_click=_limpar_filtros,
                args=(tuple(tecnicos_ativos),),
                use_container_width=True,
            )

        if isinstance(periodo, tuple) and len(periodo) == 2:
            st.session_state["f_periodo_inicio"], st.session_state["f_periodo_fim"] = periodo
            preset_atual = st.session_state.get("f_periodo_preset")
            if preset_atual in _DIAS_PRESET and periodo != periodo_preset(preset_atual):
                st.session_state["f_periodo_preset"] = "Personalizado"

        linha2 = st.columns(4)
        with linha2[0]:
            st.multiselect("Técnico", tecnicos_opcoes, key="f_tecnicos", placeholder="Todos")
        with linha2[1]:
            st.multiselect(
                "Categoria", list(options.get("categorias") or []),
                key="f_categorias", placeholder="Todas",
            )
        with linha2[2]:
            st.multiselect(
                "Departamento", list(options.get("departamentos") or []),
                key="f_departamentos", placeholder="Todos",
            )
        with linha2[3]:
            st.multiselect("Prioridade", prioridades_opcoes, key="f_prioridades", placeholder="Todas")

        linha3 = st.columns(2)
        with linha3[0]:
            st.multiselect(
                "Situação",
                list(options.get("situacoes") or []),
                key="f_situacoes",
                placeholder="Todas",
                help="Situação é definida automaticamente pelo TomTicket a partir do ciclo de interação.",
            )
        with linha3[1]:
            st.multiselect(
                "Etapa do fluxo",
                list(ETAPAS_FILTRO),
                key="f_status",
                placeholder="Todas",
                help=(
                    "Etapa derivada do Status manual definido pelos técnicos, combinada com a "
                    "Situação automática. O status original continua na tabela detalhada."
                ),
            )

        chips = chips_ativos(st.session_state, padrao)
        if chips:
            st.caption("Filtros ativos: " + "  ·  ".join(chips))

    return DashboardFilters(
        start_date=st.session_state["f_periodo_inicio"],
        end_date=st.session_state["f_periodo_fim"],
        tecnicos=list(st.session_state["f_tecnicos"]),
        categorias=list(st.session_state["f_categorias"]),
        departamentos=list(st.session_state["f_departamentos"]),
        prioridades=list(st.session_state["f_prioridades"]),
        situacoes=list(st.session_state["f_situacoes"]),
        etapas=list(st.session_state["f_status"]),
        protocolo=(st.session_state.get("f_protocolo") or "").strip() or None,
    )


def exibir_contador(n_recorte: int, n_backlog: int | None = None) -> None:
    """Contador permanente do recorte, chamado pela página após a carga."""
    st.caption(contador_texto(n_recorte, n_backlog))


def estado_vazio(chave: str, mensagem: str = "Nenhum chamado neste recorte.") -> None:
    """Estado vazio desenhado com ação de limpar filtros (seção 9)."""
    st.info(mensagem)
    tecnicos_ativos = st.session_state.get("_tecnicos_ativos_padrao") or []
    if st.button("Limpar filtros", key=f"limpar_vazio_{chave}"):
        _limpar_filtros(tuple(tecnicos_ativos))
        st.rerun()
