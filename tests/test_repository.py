import sqlite3
from datetime import datetime

from sqlalchemy import select

from database.models import PurchaseStatusHistory, Tecnico, TicketCustomFieldValue, TicketReply
from database.repository import Repository
from services.normalizacao import normalizar_detalhe_ticket, normalizar_ticket


def test_repository_can_activate_and_deactivate_technician(tmp_path):
    repository = Repository(tmp_path / "technician-active.db")
    with repository.session() as session:
        session.add(Tecnico(tecnico_id="1", nome="Ana", ativo=True))
        session.commit()

    assert repository.set_tecnico_ativo("1", False)
    with repository.session() as session:
        assert session.get(Tecnico, "1").ativo is False


def test_repository_is_idempotent(tmp_path):
    repository = Repository(tmp_path / "test.db")
    values = normalizar_ticket({"id": 99, "subject": "Teste", "priority": 2})

    with repository.session() as session:
        ticket, created = repository.upsert_ticket(session, values)
        session.commit()
        assert created

    with repository.session() as session:
        ticket, created = repository.upsert_ticket(session, values)
        session.commit()
        assert not created

    with repository.session() as session:
        assert session.get(type(ticket), "99").assunto == "Teste"


def test_purchase_status_history_is_idempotent(tmp_path):
    repository = Repository(tmp_path / "purchase-history.db")
    changed_at = datetime(2026, 12, 19, 10, 0)
    observed_at = datetime(2026, 12, 19, 11, 0)

    with repository.session() as session:
        repository.upsert_ticket(session, normalizar_ticket({"id": 501, "subject": "Compra"}))
        first = repository.record_purchase_status_history(
            session, "501", None, "Compras - 2 Cotação", changed_at, observed_at, "api_apply_date"
        )
        second = repository.record_purchase_status_history(
            session, "501", None, "Compras - 2 Cotação", changed_at, observed_at, "api_apply_date"
        )
        session.commit()
        rows = list(session.scalars(select(PurchaseStatusHistory)).all())

    assert first is True
    assert second is False
    assert len(rows) == 1
    assert rows[0].status_to == "Compras - 2 Cotação"


def test_repository_migrates_integer_ticket_id(tmp_path):
    database_path = tmp_path / "legacy.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE tickets (ticket_id INTEGER PRIMARY KEY, assunto TEXT)")
        connection.execute("INSERT INTO tickets (ticket_id, assunto) VALUES (?, ?)", (99, "Legado"))

    repository = Repository(database_path)
    Repository(database_path)

    with sqlite3.connect(database_path) as connection:
        ticket_id_type = connection.execute("PRAGMA table_info(tickets)").fetchall()[0][2]
        assunto = connection.execute("SELECT assunto FROM tickets WHERE ticket_id = ?", ("99",)).fetchone()[0]

    assert "VARCHAR" in ticket_id_type.upper()
    assert assunto == "Legado"


def test_repository_adds_detail_counters_to_existing_sync_runs(tmp_path):
    database_path = tmp_path / "legacy-runs.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "CREATE TABLE sync_runs ("
            "id INTEGER PRIMARY KEY, tipo TEXT, iniciada_em DATETIME, concluida_em DATETIME, "
            "status TEXT, itens_recebidos INTEGER, itens_criados INTEGER, "
            "itens_atualizados INTEGER, mensagem_erro TEXT)"
        )

    repository = Repository(database_path)
    run = repository.start_sync("complete")

    assert run.detalhes_consultados == 0
    assert run.interacoes_recebidas == 0


def test_repository_replaces_detail_snapshot(tmp_path):
    repository = Repository(tmp_path / "detail.db")
    ticket_values = normalizar_ticket({
        "id": "ticket-1",
        "subject": "Ticket",
        "creation_date": "2026-01-02 00:00:00",
    })
    first_detail = normalizar_detalhe_ticket({
        "id": "ticket-1",
        "custom_fields": {
            "open": [{"id": "field-1", "label": "Tipo", "value": "Sim"}],
            "closed": [],
            "evaluation": [],
        },
        "replies": [{"id": "reply-1", "sender_type": "A", "date": "2026-01-02 01:00:00"}],
        "staggered": [],
    })

    with repository.session() as session:
        repository.upsert_ticket(session, ticket_values)
        repository.replace_ticket_detail(session, first_detail)
        session.commit()

    empty_snapshot = normalizar_detalhe_ticket({
        "id": "ticket-1",
        "custom_fields": {"open": [], "closed": [], "evaluation": []},
        "replies": [],
        "staggered": [],
    })
    with repository.session() as session:
        repository.replace_ticket_detail(session, empty_snapshot)
        session.commit()

    with repository.session() as session:
        assert session.query(TicketCustomFieldValue).count() == 0
        assert session.query(TicketReply).count() == 0
