from __future__ import annotations

from datetime import datetime, timedelta, timezone
from time import monotonic, sleep

from config.settings import Settings
from database.repository import Repository
from services.normalizacao import normalizar_ticket
from services.tomticket import TomTicketClient, TomTicketError


class SyncJob:
    def __init__(self, settings: Settings, repository: Repository):
        self.settings = settings
        self.repository = repository
        self.client = TomTicketClient(
            settings.tomticket_api_url,
            settings.tomticket_api_token,
            settings.tomticket_timeout_seconds,
        )
        self._last_request = 0.0

    def run(self, incremental: bool = False) -> int:
        tipo = "incremental" if incremental else "complete"
        run = self.repository.start_sync(tipo)
        received = 0
        created = 0
        updated = 0

        try:
            filters = {}
            if incremental:
                last_sync = self.repository.last_successful_sync()
                if last_sync and last_sync.concluida_em:
                    now = datetime.now(timezone.utc).replace(tzinfo=None)
                    reference = max(last_sync.concluida_em, now - timedelta(days=90))
                else:
                    reference = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=90)
                filters["last_update_ge"] = reference.strftime("%Y-%m-%d %H:%M:%S")

            with self.repository.session() as session:
                for payload in self._iter_tickets(filters):
                    received += 1
                    values = normalizar_ticket(payload)
                    _, was_created = self.repository.upsert_ticket(session, values)
                    created += int(was_created)
                    updated += int(not was_created)

                    tecnico_id = values.get("tecnico_id")
                    tecnico_nome = values.get("tecnico_nome")
                    if tecnico_id and tecnico_nome:
                        _, _ = self.repository.upsert_tecnico(session, {
                            "tecnico_id": str(tecnico_id),
                            "nome": str(tecnico_nome),
                            "ativo": True,
                        })

                    categoria_id = values.get("categoria_id")
                    categoria_nome = values.get("categoria_nome")
                    if categoria_id and categoria_nome:
                        _, _ = self.repository.upsert_categoria(session, {
                            "categoria_id": str(categoria_id),
                            "nome": str(categoria_nome),
                            "ativa": True,
                        })

                session.commit()

            self.repository.finish_sync(run.id, "success", received, created, updated)
            return received
        except Exception as exc:
            error = str(exc) or exc.__class__.__name__
            self.repository.finish_sync(run.id, "failed", received, created, updated, error)
            raise

    def _iter_tickets(self, filters: dict[str, str]):
        for ticket in self.client.iter_tickets(self.settings.tomticket_page_size, **filters):
            elapsed = monotonic() - self._last_request
            if elapsed < 1 / 3:
                sleep(1 / 3 - elapsed)
            self._last_request = monotonic()
            yield ticket
