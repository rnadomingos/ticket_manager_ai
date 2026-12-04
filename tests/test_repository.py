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
        assert session.get(type(ticket), 99).assunto == "Teste"
