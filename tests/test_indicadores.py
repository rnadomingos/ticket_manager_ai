from datetime import date, datetime

from database.models import Ticket, TicketDetail, TicketReply
from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    average_resolution,
    average_satisfaction,
    backlog_by_day,
    category_distribution,
    count_open,
    count_resolved,
    evolution_by_day,
    performance_summary,
    priority_distribution,
    ranking,
    sla_distribution,
    translate_priority,
    agent_interactions_by_day,
)


def ticket(ticket_id: str, **values) -> Ticket:
    defaults = {"ticket_id": ticket_id, "assunto": "Teste", "situacao_nome": None}
    defaults.update(values)
    return Ticket(**defaults)


def test_basic_ticket_indicators_ignore_missing_values():
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2), tempo_resolucao=4, avaliacao_nota=8),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None, tempo_resolucao=None, avaliacao_nota=None),
        ticket("3", data_abertura=datetime(2026, 12, 3), data_fechamento=datetime(2026, 12, 4), tempo_resolucao=8, avaliacao_nota=10),
    ]

    assert count_open(tickets) == 1
    assert count_resolved(tickets) == 2
    assert average_resolution(tickets) == 6
    assert average_satisfaction(tickets) == 9


def test_distribution_and_fallbacks():
    tickets = [
        ticket("1", categoria_nome="ERP", prioridade="Alta", sla_status="Dentro"),
        ticket("2", categoria_nome=None, prioridade=None, sla_status=None),
    ]

    assert category_distribution(tickets) == {"ERP": 1, "Sem categoria": 1}
    assert priority_distribution(tickets) == {"Alta": 1, "Sem prioridade": 1}
    assert sla_distribution(tickets) == {"Dentro": 1}


def test_evolution_and_backlog_fill_empty_days():
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=None),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2)),
    ]

    evolution = evolution_by_day(tickets, date(2026, 12, 1), date(2026, 12, 3))
    assert evolution["abertos"].tolist() == [2, 0, 0]
    assert evolution["resolvidos"].tolist() == [0, 1, 0]

    backlog = backlog_by_day(tickets, date(2026, 12, 1), date(2026, 12, 3))
    assert backlog["backlog"].tolist() == [2, 1, 1]


def test_performance_counts_details_and_separates_replies(tmp_path):
    repository = Repository(tmp_path / "performance.db")

    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="1", assunto="ERP", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2), tempo_resolucao=3, avaliacao_nota=9),
            Ticket(ticket_id="2", assunto="Redes", tecnico_nome="Bruno", data_abertura=datetime(2026, 12, 1), data_fechamento=None),
        ])
        session.add(TicketDetail(ticket_id="1", first_reply_date=datetime(2026, 12, 1, 10)))
        session.add_all([
            TicketReply(ticket_id="1", reply_id="c1", sender_type="C", date=datetime(2026, 12, 1, 10)),
            TicketReply(ticket_id="1", reply_id="a1", sender_type="A", date=datetime(2026, 12, 1, 11)),
        ])
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))
    frame, totals = performance_summary(repository, filters)

    ana = frame.loc[frame["tecnico"] == "Ana"].iloc[0]
    assert ana["chamados_resolvidos"] == 1
    assert ana["chamados_primeira_interacao"] == 1
    assert ana["interacoes_usuario"] == 1
    assert ana["interacoes_agente"] == 1
    assert totals["interacoes_usuario"] == 1


def test_ranking_requires_available_values():
    frame = __import__("pandas").DataFrame([
        {"tecnico": "Ana", "tempo_medio_resolucao": 2, "satisfacao": 9, "chamados_resolvidos": 5},
        {"tecnico": "Bruno", "tempo_medio_resolucao": None, "satisfacao": None, "chamados_resolvidos": 2},
    ])

    assert ranking(frame, "tempo_medio_resolucao", ascending=True)["tecnico"].tolist() == ["Ana"]
    assert ranking(frame, "satisfacao")["tecnico"].tolist() == ["Ana"]
    assert ranking(frame, "chamados_resolvidos")["tecnico"].tolist() == ["Ana", "Bruno"]


def test_priority_translation():
    assert translate_priority("1") == "Baixa"
    assert translate_priority("2") == "Média"
    assert translate_priority("3") == "Alta"
    assert translate_priority("4") == "Crítica"


def test_agent_interactions_by_day(tmp_path):
    repository = Repository(tmp_path / "interactions.db")

    with repository.session() as session:
        session.add(Ticket(ticket_id="1", assunto="ERP", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 1)))
        session.add_all([
            TicketReply(ticket_id="1", reply_id="a1", sender_type="A", date=datetime(2026, 12, 2, 10)),
            TicketReply(ticket_id="1", reply_id="a2", sender_type="A", date=datetime(2026, 12, 2, 11)),
        ])
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 3))
    daily, table = agent_interactions_by_day(repository, filters)

    assert "Ana" in daily.columns
    assert daily.loc[daily["data"] == date(2026, 12, 2), "Ana"].iloc[0] == 2
    assert table["interacoes"].sum() == 2
