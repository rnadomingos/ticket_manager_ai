from config.settings import Settings
from database.repository import Repository
from jobs.sync_tomticket import SyncJob


def test_sync_registers_success(monkeypatch, tmp_path):
    settings = Settings(tomticket_api_token="secret", sqlite_database_path=str(tmp_path / "test.db"))
    repository = Repository(settings.database_path)
    job = SyncJob(settings, repository)

    monkeypatch.setattr(job.client, "iter_tickets", lambda *args, **kwargs: iter([
        {"id": 1, "subject": "Ticket 1", "operator": {"id": 5, "name": "Ana"}, "category": {"id": 3, "name": "ERP"}}
    ]))

    count = job.run()

    assert count == 1
    with repository.session() as session:
        run = repository.last_successful_sync()
        assert run.status == "success"
        assert run.itens_recebidos == 1
