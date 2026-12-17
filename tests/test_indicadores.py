from datetime import date, datetime

from database.models import Tecnico, Ticket, TicketDetail, TicketReply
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
    aging_distribution,
    aging_summary,
    ticket_age_days,
    without_recent_update,
    is_purchase_ticket,
    purchase_phase,
    purchase_distribution,
    load_filter_options,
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


def test_active_technician_options_are_separated(tmp_path):
    repository = Repository(tmp_path / "active-technicians.db")
    with repository.session() as session:
        session.add_all([
            Tecnico(tecnico_id="1", nome="Ana", ativo=True),
            Tecnico(tecnico_id="2", nome="Bruno", ativo=False),
            Ticket(ticket_id="1", tecnico_nome="Carlos", data_abertura=datetime(2026, 12, 1)),
        ])
        session.commit()

    options = load_filter_options(repository)

    assert options["tecnicos_ativos"] == ["Ana"]
    assert options["tecnicos_inativos"] == ["Bruno"]
    assert options["tecnicos_sem_cadastro"] == ["Carlos"]


def test_multiple_filters_use_or_within_and_across_dimensions(tmp_path):
    from services.indicadores import load_tickets

    repository = Repository(tmp_path / "multiple-filters.db")
    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="1", tecnico_nome="Ana", categoria_nome="ERP", situacao_nome="Em andamento", data_abertura=datetime(2026, 12, 1)),
            Ticket(ticket_id="2", tecnico_nome="Bruno", categoria_nome="ERP", situacao_nome="Em andamento", data_abertura=datetime(2026, 12, 2)),
            Ticket(ticket_id="3", tecnico_nome="Carlos", categoria_nome="Redes", situacao_nome="Finalizado", data_abertura=datetime(2026, 12, 3)),
        ])
        session.commit()

    filters = DashboardFilters(
        date(2026, 12, 1),
        date(2026, 12, 31),
        tecnicos=["Ana", "Bruno"],
        categorias=["ERP"],
        situacoes=["Em andamento"],
    )

    assert {ticket.ticket_id for ticket in load_tickets(repository, filters)} == {"1", "2"}


def test_priority_translation():
    assert translate_priority("1") == "Baixa"
    assert translate_priority("2") == "Média"
    assert translate_priority("3") == "Alta"
    assert translate_priority("4") == "Crítica"


def test_purchase_classification_and_phases():
    by_category = ticket("1", categoria_nome="Orçamento/Indicação para compra")
    by_subject = ticket("2", assunto="Solicitação de compra de headset")
    by_status = ticket("3", status_nome="Compras - 5 Compra Efetivada")
    unknown = ticket("4", status_nome="Aguardando atualização")
    missing = ticket("5", assunto="ERP indisponível", status_nome=None)

    assert is_purchase_ticket(by_category)
    assert is_purchase_ticket(by_subject)
    assert is_purchase_ticket(by_status)
    assert not is_purchase_ticket(unknown)
    assert not is_purchase_ticket(missing)
    assert purchase_phase(by_status) == "Compra Efetivada"
    assert purchase_phase(unknown) == "Outros status"
    assert purchase_phase(missing) == "Status não informado"
    assert purchase_distribution([by_category, by_subject, by_status, unknown, missing]) == {
        "Compra Efetivada": 1,
        "Status não informado": 2,
    }


def test_ticket_aging_and_buckets():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 31), data_fechamento=None),
        ticket("2", data_abertura=datetime(2026, 12, 23), data_fechamento=None),
        ticket("3", data_abertura=datetime(2026, 12, 15), data_fechamento=None),
        ticket("4", data_abertura=datetime(2026, 11, 1), data_fechamento=None),
        ticket("5", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 1)),
    ]

    assert ticket_age_days(tickets[0], reference) == 0
    assert ticket_age_days(tickets[4], reference) is None
    assert aging_distribution(tickets, reference) == {
        "0-7 dias": 1,
        "8-15 dias": 1,
        "16-30 dias": 1,
        "31-60 dias": 1,
        "Mais de 60 dias": 0,
    }
    summary = aging_summary(tickets, reference)
    assert summary["idade_media"] == 21
    assert summary["idade_mediana"] == 12
    assert summary["idade_maxima"] == 60


def test_without_recent_update_uses_last_update_or_status_fallback():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=None, ultima_atualizacao=datetime(2026, 12, 20)),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None, status_aplicado_em=datetime(2026, 12, 10)),
        ticket("3", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 20), ultima_atualizacao=datetime(2026, 12, 1)),
    ]

    assert without_recent_update(tickets, reference, 7) == 2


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
