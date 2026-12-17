from config.settings import Settings
from database.repository import Repository
from jobs.sync_tomticket import SyncJob
from jobs.sync_tomticket import _format_api_datetime
from database.models import SyncRun, Tecnico, TicketDetail, TicketReply
from services.tomticket import TomTicketRateLimitError
from datetime import datetime, timezone


def test_sync_registers_success(monkeypatch, tmp_path):
    settings = Settings(tomticket_api_token="secret", sqlite_database_path=str(tmp_path / "test.db"))
    repository = Repository(settings.database_path)
    job = SyncJob(settings, repository)
    with repository.session() as session:
        session.add(Tecnico(tecnico_id="5", nome="Ana", ativo=False))
        session.commit()

    monkeypatch.setattr(job.client, "iter_tickets", lambda *args, **kwargs: iter([
        {
            "id": "ticket-1",
            "subject": "Ticket 1",
            "creation_date": "2026-12-03 10:00:00",
            "operator": {"id": 5, "name": "Ana"},
            "category": {"id": 3, "name": "ERP"},
        }
    ]))
    monkeypatch.setattr(job.client, "get_ticket_custom_fields", lambda: [])
    monkeypatch.setattr(job.client, "get_ticket_detail", lambda ticket_id: {
        "id": ticket_id,
        "first_reply_date": "2026-12-03 10:30:00",
        "custom_fields": {
            "open": [{"id": "57b34346b2d53ddde5cce3517e302655", "label": "Tipo Infra", "value": "Sim"}],
            "closed": [],
            "evaluation": [],
        },
        "replies": [
            {"id": "reply-1", "sender_type": "C", "date": "2026-12-03 10:20:00"},
            {"id": "reply-2", "sender_type": "A", "date": "2026-12-03 10:30:00"},
        ],
        "staggered": [],
    })

    count = job.run()

    assert count == 1
    with repository.session() as session:
        run = repository.last_successful_sync()
        assert run.status == "success"
        assert run.itens_recebidos == 1
        assert run.detalhes_consultados == 1
        assert run.interacoes_recebidas == 2
        assert session.get(TicketDetail, "ticket-1").tipo_infra
        assert session.query(TicketReply).filter_by(ticket_id="ticket-1").count() == 2
        assert session.get(Tecnico, "5").ativo is False


def test_sync_skips_details_before_configured_date(monkeypatch, tmp_path):
    settings = Settings(tomticket_api_token="secret", sqlite_database_path=str(tmp_path / "test.db"))
    repository = Repository(settings.database_path)
    job = SyncJob(settings, repository)
    monkeypatch.setattr(job.client, "iter_tickets", lambda *args, **kwargs: iter([
        {"id": "old-ticket", "subject": "Ticket antigo", "creation_date": "2025-12-31 23:59:59"}
    ]))
    monkeypatch.setattr(job.client, "get_ticket_custom_fields", lambda: [])
    detail_calls = []
    monkeypatch.setattr(job.client, "get_ticket_detail", lambda ticket_id: detail_calls.append(ticket_id))

    assert job.run() == 1
    assert detail_calls == []
    assert repository.last_successful_sync().detalhes_consultados == 0


def test_incremental_datetime_uses_sao_paulo_offset():
    reference = datetime(2026, 12, 1, 3, 0, 0, tzinfo=timezone.utc)

    assert _format_api_datetime(reference) == "2026-12-01 00:00:00-0300"


def test_incremental_datetime_assumes_naive_value_is_utc():
    reference = datetime(2026, 12, 1, 3, 0, 0)

    assert _format_api_datetime(reference) == "2026-12-01 00:00:00-0300"


def test_rate_limit_failure_marks_sync_as_failed(monkeypatch, tmp_path):
    settings = Settings(tomticket_api_token="secret", sqlite_database_path=str(tmp_path / "test.db"))
    repository = Repository(settings.database_path)
    job = SyncJob(settings, repository)
    monkeypatch.setattr(
        job.client,
        "get_ticket_custom_fields",
        lambda: (_ for _ in ()).throw(TomTicketRateLimitError("HTTP 429 after retries")),
    )

    try:
        job.run()
    except TomTicketRateLimitError:
        pass
    else:
        raise AssertionError("Expected the exhausted rate limit to fail the sync")

    with repository.session() as session:
        run = session.query(SyncRun).one()
        assert run.status == "failed"
        assert "429" in run.mensagem_erro
