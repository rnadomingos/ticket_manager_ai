"""Blueprint 16 (Sprint 10): filtros globais, navegação agrupada e cache."""

from datetime import date, datetime
from pathlib import Path

from components.filtros import (
    chips_ativos,
    contador_texto,
    estado_padrao,
    load_tickets_cached,
    periodo_preset,
)
from components.formatacao import decimal, dias, numero, percentual
from database.models import SyncRun, Ticket
from database.repository import Repository
from services.indicadores import DashboardFilters

HOJE = date(2026, 12, 22)
RAIZ = Path(__file__).resolve().parents[1]


def test_presets_de_periodo_e_padrao_30_dias():
    assert periodo_preset("7 dias", HOJE) == (date(2026, 12, 16), HOJE)
    assert periodo_preset("30 dias", HOJE) == (date(2026, 11, 23), HOJE)
    assert periodo_preset("90 dias", HOJE) == (date(2026, 9, 24), HOJE)


def test_estado_padrao_tecnicos_ativos_e_chaves_do_blueprint():
    """Critério 11.3 (parte pura): padrão e chaves estáveis da seção 7.2."""
    estado = estado_padrao(["Ana", "Bruno"], HOJE)

    assert estado["f_periodo_inicio"] == date(2026, 11, 23)
    assert estado["f_periodo_fim"] == HOJE
    assert estado["f_tecnicos"] == ["Ana", "Bruno"]
    for chave in (
        "f_periodo_inicio", "f_periodo_fim", "f_tecnicos", "f_categorias",
        "f_departamentos", "f_prioridades", "f_situacoes", "f_status",
    ):
        assert chave in estado
    assert estado["f_categorias"] == []
    assert estado["f_status"] == []


def test_limpar_filtros_restaura_padrao():
    """Critério 11.3: limpar volta a 30 dias e técnicos ativos."""
    alterado = estado_padrao(["Ana"], HOJE)
    alterado.update({
        "f_periodo_inicio": date(2026, 1, 1),
        "f_tecnicos": ["Sem técnico"],
        "f_categorias": ["ERP"],
        "f_protocolo": "123",
    })

    limpo = estado_padrao(["Ana"], HOJE)

    assert limpo != alterado
    assert limpo["f_tecnicos"] == ["Ana"]
    assert limpo["f_categorias"] == []
    assert limpo["f_protocolo"] == ""
    assert (limpo["f_periodo_inicio"], limpo["f_periodo_fim"]) == periodo_preset("30 dias", HOJE)


def test_chips_e_contador_refletem_recorte():
    """Critério 11.6: chips e contador refletem exatamente o recorte."""
    padrao = estado_padrao(["Ana", "Bruno"], HOJE)
    assert chips_ativos(padrao, padrao) == []

    valores = dict(padrao)
    valores.update({
        "f_tecnicos": ["Ana", "Sem técnico"],
        "f_departamentos": ["Suporte"],
        "f_status": ["Em atendimento"],
        "f_protocolo": "20261201",
    })
    chips = chips_ativos(valores, padrao)
    assert "Técnico: Ana, Sem técnico" in chips
    assert "Departamento: Suporte" in chips
    assert "Etapa: Em atendimento" in chips
    assert "Protocolo: 20261201" in chips

    valores["f_categorias"] = []
    valores["f_tecnicos"] = []
    assert "Técnico: todos" in chips_ativos(valores, padrao)

    assert contador_texto(911) == "911 chamados neste recorte"
    assert contador_texto(911, 348) == "911 chamados neste recorte · 348 no backlog atual"


def test_formatacao_pt_br():
    assert numero(15083) == "15.083"
    assert decimal(1234.5) == "1.234,5"
    assert percentual(87.54) == "87,5%"
    assert percentual(None) == "Indisponível"
    assert dias(12.5) == "12,5 dias"


def test_navegacao_agrupada_sem_pagina_orfa():
    """Critério 11.7: grupos e nomes da seção 6, nenhuma página órfã."""
    app = (RAIZ / "app.py").read_text(encoding="utf-8")
    for grupo in ("Visão Geral", "Operação", "Demanda", "Equipe", "Áreas", "Administração"):
        assert f'"{grupo}"' in app
    for titulo in (
        "Executivo", "Backlog & Idade", "Gargalos", "SLA", "Demandas",
        "Desempenho", "Compras", "RH", "Gestão de Técnicos",
    ):
        assert f'title="{titulo}"' in app
    assert "SQLITE_DATABASE_PATH" not in app  # home sem caminho do banco

    arquivos = {path.name for path in (RAIZ / "pages").glob("*.py")}
    assert len(arquivos) == len(set(arquivos))
    for arquivo in arquivos:
        assert f"pages/{arquivo}" in app, f"página órfã: {arquivo}"
    # Prefixo duplicado 4_ eliminado.
    prefixos = [arquivo.split("_", 1)[0] for arquivo in arquivos]
    assert len(prefixos) == len(set(prefixos))


def test_nenhuma_pagina_monta_filtro_global_proprio():
    """Seção 8.3: páginas consomem a barra global, sem sidebar de filtros."""
    for pagina in (RAIZ / "pages").glob("*.py"):
        texto = pagina.read_text(encoding="utf-8")
        assert "st.sidebar" not in texto, pagina.name
        if pagina.name != "9_Gestao_Tecnicos.py":
            assert "barra_filtros_globais" in texto, pagina.name


def test_cache_invalida_quando_sincronizacao_conclui(tmp_path):
    """Critério 11.9: cache não serve dado anterior à última sincronização."""
    repository = Repository(tmp_path / "cache.db")
    with repository.session() as session:
        session.add(Ticket(ticket_id="1", data_abertura=datetime(2026, 12, 2)))
        session.add(SyncRun(tipo="full", status="success",
                            concluida_em=datetime(2026, 12, 22, 10, 0)))
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))
    assert {ticket.ticket_id for ticket in load_tickets_cached(repository, filters)} == {"1"}

    # Sem nova sincronização, a mesma chave serve o cache.
    with repository.session() as session:
        session.add(Ticket(ticket_id="2", data_abertura=datetime(2026, 12, 3)))
        session.commit()
    assert {ticket.ticket_id for ticket in load_tickets_cached(repository, filters)} == {"1"}

    # Sincronização concluída muda a chave: dado novo aparece.
    with repository.session() as session:
        session.add(SyncRun(tipo="full", status="success",
                            concluida_em=datetime(2026, 12, 22, 11, 0)))
        session.commit()
    assert {ticket.ticket_id for ticket in load_tickets_cached(repository, filters)} == {"1", "2"}
