"""Blueprint 16 (Sprint 10): população operacional, escopos e etapas do fluxo."""

from datetime import date, datetime

from components.escopo import (
    BACKLOG_ATUAL,
    COORTE_DO_PERIODO,
    count_backlog,
    count_coorte,
    selo_texto,
)
from database.models import Ticket
from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    etapa_do_chamado,
    etapa_fluxo,
    load_filter_options,
    load_tickets,
)

INICIO = date(2026, 12, 1)
FIM = date(2026, 12, 31)


def _repository(tmp_path, tickets):
    repository = Repository(tmp_path / "escopo.db")
    with repository.session() as session:
        session.add_all(tickets)
        session.commit()
    return repository


def test_populacao_operacional_do_periodo_contrato(tmp_path):
    """Critério 11.1: aberto antigo entra, fechado no período entra,
    fechado fora do período não entra."""
    repository = _repository(tmp_path, [
        Ticket(ticket_id="aberto-antigo", data_abertura=datetime(2025, 1, 10), data_fechamento=None),
        Ticket(ticket_id="fechado-no-periodo", data_abertura=datetime(2026, 11, 20),
               data_fechamento=datetime(2026, 12, 10)),
        Ticket(ticket_id="fechado-fora", data_abertura=datetime(2026, 10, 1),
               data_fechamento=datetime(2026, 11, 15)),
        Ticket(ticket_id="aberto-futuro", data_abertura=datetime(2027, 1, 5), data_fechamento=None),
    ])

    tickets = load_tickets(repository, DashboardFilters(INICIO, FIM))

    assert {ticket.ticket_id for ticket in tickets} == {"aberto-antigo", "fechado-no-periodo"}


def test_departamento_filtra_populacao(tmp_path):
    """Critério 11.4: Departamento filtra de fato a população exibida."""
    repository = _repository(tmp_path, [
        Ticket(ticket_id="1", departamento_nome="Suporte", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="2", departamento_nome="Fiscal", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="3", departamento_nome=None, data_abertura=datetime(2026, 12, 2)),
    ])

    filters = DashboardFilters(INICIO, FIM, departamentos=["Suporte"])
    assert {ticket.ticket_id for ticket in load_tickets(repository, filters)} == {"1"}

    options = load_filter_options(repository)
    assert options["departamentos"] == ["Fiscal", "Suporte"]
    assert "Em atendimento" in options["etapas"]


def test_busca_por_protocolo(tmp_path):
    repository = _repository(tmp_path, [
        Ticket(ticket_id="1", protocol="20261201001", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="2", protocol="20261202002", data_abertura=datetime(2026, 12, 2)),
    ])

    filters = DashboardFilters(INICIO, FIM, protocolo="1201001")
    assert {ticket.ticket_id for ticket in load_tickets(repository, filters)} == {"1"}


def test_sem_tecnico_somente_com_opcao_explicita_ou_selecao_vazia(tmp_path):
    """Critério 11.5: comportamento de chamados sem técnico (seção 7.4)."""
    repository = _repository(tmp_path, [
        Ticket(ticket_id="1", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="2", tecnico_nome=None, data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="3", tecnico_nome="  ", data_abertura=datetime(2026, 12, 2)),
    ])

    def ids(**kwargs):
        filters = DashboardFilters(INICIO, FIM, **kwargs)
        return {ticket.ticket_id for ticket in load_tickets(repository, filters)}

    assert ids(tecnicos=["Ana"]) == {"1"}
    assert ids(tecnicos=["Sem técnico"]) == {"2", "3"}
    assert ids(tecnicos=["Ana", "Sem técnico"]) == {"1", "2", "3"}
    assert ids(tecnicos=[]) == {"1", "2", "3"}
    assert ids() == {"1", "2", "3"}


def test_etapa_precedencia_situacao_terminal():
    """Situação terminal manda, independente do Status manual."""
    assert etapa_fluxo("Finalizada", "Em andamento") == "Fechado"
    assert etapa_fluxo("Finalizado", "Solucionado") == "Fechado"
    assert etapa_fluxo("Cancelada", "Em andamento") == "Cancelada"


def test_etapa_mapeamento_status_validados():
    """Tabela da seção 7.5, incluindo as classificações validadas em 22/12/2026."""
    assert etapa_fluxo(None, "Atendente Vinculado") == "Novo/Triagem"
    assert etapa_fluxo(None, "Vinculado") == "Novo/Triagem"
    assert etapa_fluxo(None, "Em andamento") == "Em atendimento"
    assert etapa_fluxo(None, "Stand-by") == "Em atendimento"
    assert etapa_fluxo(None, "Solucionado") == "Em atendimento"
    assert etapa_fluxo(None, "Preparação - Aguarda Validação") == "Em atendimento"
    assert etapa_fluxo(None, "Preparação - Aguarda Entrega de Máquina Nova") == "Em atendimento"
    assert etapa_fluxo(None, "Preparação - Aguarda Configuração") == "Em atendimento"
    assert etapa_fluxo(None, "Compras - 1 Especificação Técnica") == "Em atendimento"
    assert etapa_fluxo(None, "Compras - 7 Preparação / Instalação") == "Em atendimento"
    assert etapa_fluxo(None, "Compras - 8 Entrega") == "Em atendimento"
    assert etapa_fluxo(None, "Aguarda Cliente") == "Aguardando cliente"
    assert etapa_fluxo(None, "Dependência de Terceiros") == "Aguardando terceiros"
    assert etapa_fluxo(None, "Aguarda Visita - GBA") == "Aguardando terceiros"
    assert etapa_fluxo(None, "Aguarda Visita - GMM") == "Aguardando terceiros"
    assert etapa_fluxo(None, "Compras - 3 Wise / Solicitação de Compra") == "Aguardando terceiros"
    assert etapa_fluxo(None, "Compras - 6 Recebido") == "Aguardando terceiros"


def test_etapa_status_em_branco_usa_situacao_de_interacao():
    assert etapa_fluxo("Aguardando resposta do cliente", "") == "Aguardando cliente"
    assert etapa_fluxo("Respondido pelo atendente", None) == "Aguardando cliente"
    assert etapa_fluxo("Aguardando resposta do atendente", None) == "Em atendimento"
    assert etapa_fluxo("Respondido pelo cliente", None) == "Em atendimento"
    assert etapa_fluxo("Novo chamado", None) == "Novo/Triagem"
    assert etapa_fluxo("Aguardando interação do atendente", None) == "Novo/Triagem"
    assert etapa_fluxo(None, None) == "Novo/Triagem"


def test_etapa_status_nao_mapeado_nao_classificado():
    assert etapa_fluxo(None, "Status Recém-Criado") == "Não classificado"
    ticket = Ticket(ticket_id="1", situacao_nome="Aguardando interação do atendente",
                    status_nome="Status Recém-Criado")
    assert etapa_do_chamado(ticket) == "Não classificado"


def test_filtro_global_por_etapa(tmp_path):
    repository = _repository(tmp_path, [
        Ticket(ticket_id="1", status_nome="Solucionado", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="2", status_nome="Dependência de Terceiros", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="3", status_nome="Status Recém-Criado", data_abertura=datetime(2026, 12, 2)),
        Ticket(ticket_id="4", situacao_nome="Finalizada", status_nome="Em andamento",
               data_abertura=datetime(2026, 12, 2), data_fechamento=datetime(2026, 12, 20)),
    ])

    def ids(etapas):
        filters = DashboardFilters(INICIO, FIM, etapas=etapas)
        return {ticket.ticket_id for ticket in load_tickets(repository, filters)}

    assert ids(["Em atendimento"]) == {"1"}
    assert ids(["Aguardando terceiros", "Não classificado"]) == {"2", "3"}
    assert ids(["Fechado"]) == {"4"}
    assert ids([]) == {"1", "2", "3", "4"}


def test_selo_e_contagens_de_escopo():
    """Critério 11.2 (parte pura): selo com N e contagens por escopo."""
    tickets = [
        Ticket(ticket_id="1", data_abertura=datetime(2026, 12, 10), data_fechamento=None),
        Ticket(ticket_id="2", data_abertura=datetime(2025, 5, 1), data_fechamento=None),
        Ticket(ticket_id="3", data_abertura=datetime(2026, 12, 5),
               data_fechamento=datetime(2026, 12, 20), situacao_nome="Finalizada"),
        Ticket(ticket_id="4", data_abertura=datetime(2026, 12, 6),
               data_fechamento=None, situacao_nome="Cancelada"),
    ]

    assert selo_texto(BACKLOG_ATUAL, 348) == "Backlog atual · N=348"
    assert selo_texto(COORTE_DO_PERIODO, 15083) == "Coorte do período · N=15.083"
    assert count_backlog(tickets) == 2
    assert count_coorte(tickets, INICIO, FIM) == 3
