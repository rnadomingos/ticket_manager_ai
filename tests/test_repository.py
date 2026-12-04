import sqlite3

from database.repository import Repository
from services.normalizacao import normalizar_ticket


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


def test_repository_migrates_integer_ticket_id(tmp_path):
    database_path = tmp_path / "legacy.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE tickets (ticket_id INTEGER PRIMARY KEY, assunto TEXT)")
        connection.execute("INSERT INTO tickets (ticket_id, assunto) VALUES (?, ?)", (99, "Legado"))

    repository = Repository(database_path)

    with sqlite3.connect(database_path) as connection:
        ticket_id_type = connection.execute("PRAGMA table_info(tickets)").fetchall()[0][2]
        assunto = connection.execute("SELECT assunto FROM tickets WHERE ticket_id = ?", ("99",)).fetchone()[0]

    assert "VARCHAR" in ticket_id_type.upper()
    assert assunto == "Legado"
