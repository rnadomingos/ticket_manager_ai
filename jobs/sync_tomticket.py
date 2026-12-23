from __future__ import annotations

from datetime import datetime, time, timedelta, timezone

from config.settings import Settings
from database.models import Tecnico, Ticket
from database.repository import Repository
from services.normalizacao import (
    normalizar_detalhe_ticket,
    normalizar_definicoes_campos,
    normalizar_ticket,
)
from services.tomticket import TomTicketClient


def _format_api_datetime(reference_utc: datetime) -> str:
    if reference_utc.tzinfo is None:
        reference_utc = reference_utc.replace(tzinfo=timezone.utc)
    api_timezone = timezone(timedelta(hours=-3))
    return reference_utc.astimezone(api_timezone).strftime("%Y-%m-%d %H:%M:%S%z")


class SyncJob:
    def __init__(self, settings: Settings, repository: Repository):
        self.settings = settings
        self.repository = repository
        self.client = TomTicketClient(
            settings.tomticket_api_url,
            settings.tomticket_api_token,
            settings.tomticket_timeout_seconds,
            max_retries=settings.tomticket_max_retries,
            retry_base_seconds=settings.tomticket_retry_base_seconds,
            retry_max_seconds=settings.tomticket_retry_max_seconds,
            retry_jitter_seconds=settings.tomticket_retry_jitter_seconds,
            requests_per_second=settings.tomticket_requests_per_second,
        )

    def run(self, incremental: bool = False) -> int:
        tipo = "incremental" if incremental else "complete"
        run = self.repository.start_sync(tipo)
        received = 0
        created = 0
        updated = 0
        details = 0
        interactions = 0

        try:
            filters = {}
            if incremental:
                last_sync = self.repository.last_successful_sync()
                if last_sync and last_sync.concluida_em:
                    now = datetime.now(timezone.utc).replace(tzinfo=None)
                    reference = max(last_sync.concluida_em, now - timedelta(days=90))
                else:
                    reference = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=90)
                filters["last_update_ge"] = _format_api_datetime(reference)

            with self.repository.session() as session:
                field_definitions = normalizar_definicoes_campos(
                    self.client.get_ticket_custom_fields()
                )
                self.repository.replace_custom_field_definitions(session, field_definitions)

                for payload in self._iter_tickets(filters):
                    received += 1
                    values = normalizar_ticket(payload)
                    ticket_id = str(values["ticket_id"])
                    existing = session.get(Ticket, ticket_id)
                    old_status = existing.status_nome if existing is not None else None
                    _, was_created = self.repository.upsert_ticket(session, values)
                    new_status = values.get("status_nome")
                    if was_created or old_status != new_status:
                        changed_at = values.get("status_aplicado_em")
                        source = "api_apply_date" if changed_at is not None else "sync_observed"
                        observed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                        self.repository.record_purchase_status_history(
                            session,
                            ticket_id,
                            None if was_created else old_status,
                            new_status,
                            changed_at,
                            observed_at,
                            source,
                        )
                    created += int(was_created)
                    updated += int(not was_created)

                    tecnico_id = values.get("tecnico_id")
                    tecnico_nome = values.get("tecnico_nome")
                    if tecnico_id and tecnico_nome:
                        existing = session.get(Tecnico, str(tecnico_id))
                        _, _ = self.repository.upsert_tecnico(session, {
                            "tecnico_id": str(tecnico_id),
                            "nome": str(tecnico_nome),
                            "ativo": existing.ativo if existing is not None else True,
                        })

                    categoria_id = values.get("categoria_id")
                    categoria_nome = values.get("categoria_nome")
                    if categoria_id and categoria_nome:
                        _, _ = self.repository.upsert_categoria(session, {
                            "categoria_id": str(categoria_id),
                            "nome": str(categoria_nome),
                            "ativa": True,
                        })

                    opened_at = values["data_abertura"]
                    if opened_at is None:
                        raise ValueError(
                            f"Chamado {values['ticket_id']} sem creation_date; não é possível aplicar "
                            "TOMTICKET_DETAIL_START_DATE"
                        )

                    detail_start = datetime.combine(
                        self.settings.tomticket_detail_start_date,
                        time.min,
                    )
                    if opened_at >= detail_start:
                        detail_payload = self.client.get_ticket_detail(values["ticket_id"])
                        detail_values = normalizar_detalhe_ticket(detail_payload)
                        if detail_values["ticket_id"] != values["ticket_id"]:
                            raise ValueError(
                                f"ID do detalhe não corresponde ao chamado {values['ticket_id']}"
                            )
                        self.repository.replace_ticket_detail(session, detail_values)
                        details += 1
                        interactions += len(detail_values["replies"])

                session.commit()

            self.repository.finish_sync(
                run.id,
                "success",
                received,
                created,
                updated,
                details=details,
                interactions=interactions,
            )
            return received
        except Exception as exc:
            error = str(exc) or exc.__class__.__name__
            self.repository.finish_sync(
                run.id,
                "failed",
                received,
                created,
                updated,
                error,
                details=details,
                interactions=interactions,
            )
            raise

    def _iter_tickets(self, filters: dict[str, str]):
        for ticket in self.client.iter_tickets(self.settings.tomticket_page_size, **filters):
            yield ticket
