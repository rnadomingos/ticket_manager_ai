from datetime import date, datetime

from database.models import Ticket
from database.repository import Repository
from services.indicadores import DashboardFilters, kpi_summary, load_tickets


def test_dashboard_loads_old_open_and_resolved_in_period(tmp_path):
    repository = Repository(tmp_path / "dashboard.db")

    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="old-open", assunto="Backlog antigo", data_abertura=datetime(2026, 10, 1), data_fechamento=None),
            Ticket(ticket_id="resolved", assunto="Resolvido no período", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 3), tempo_resolucao=5, avaliacao_nota=8),
            Ticket(ticket_id="outside", assunto="Fechado fora", data_abertura=datetime(2026, 10, 1), data_fechamento=datetime(2026, 10, 2)),
        ])
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))
    tickets = load_tickets(repository, filters)
    summary = kpi_summary(tickets)

    assert {ticket.ticket_id for ticket in tickets} == {"old-open", "resolved"}
    assert summary["abertos"] == 1
    assert summary["resolvidos"] == 1
    assert summary["backlog"] == 1
    assert summary["tempo_medio_resolucao"] == 5
    assert summary["satisfacao"] == 8


def test_dashboard_empty_dataset(tmp_path):
    repository = Repository(tmp_path / "empty.db")
    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))

    assert load_tickets(repository, filters) == []
    assert kpi_summary([])["abertos"] == 0
    assert kpi_summary([])["tempo_medio_resolucao"] is None
