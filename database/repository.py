from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session, sessionmaker

from database.models import (
    Base,
    Categoria,
    CustomFieldDefinition,
    StaggeredTicket,
    SyncRun,
    Tecnico,
    Ticket,
    PurchaseStatusHistory,
    TicketCustomFieldValue,
    TicketDetail,
    TicketReply,
)


class Repository:
    def __init__(self, database_path: str | Path):
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{path.as_posix()}", future=True)
        self.Session = sessionmaker(self.engine, expire_on_commit=False)
        self._migrate_ticket_identifier()
        Base.metadata.create_all(self.engine)
        self._migrate_sync_run_columns()

    def _migrate_ticket_identifier(self) -> None:
        """Converte a chave ticket_id de INTEGER para TEXT em bancos existentes."""
        with self.engine.begin() as connection:
            tables = connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='tickets'"
            ).fetchall()
            if not tables:
                return

            columns = connection.exec_driver_sql("PRAGMA table_info(tickets)").fetchall()
            ticket_column = next((column for column in columns if column[1] == "ticket_id"), None)
            ticket_type = str(ticket_column[2]).upper() if ticket_column is not None else ""
            if ticket_column is None or any(marker in ticket_type for marker in ("TEXT", "CHAR", "CLOB")):
                return

            connection.exec_driver_sql("ALTER TABLE tickets RENAME TO tickets_legacy")

        Base.metadata.create_all(self.engine)

        with self.engine.begin() as connection:
            legacy_columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(tickets_legacy)").fetchall()
            }
            target_columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(tickets)").fetchall()
            }
            shared_columns = sorted(legacy_columns & target_columns)

            if shared_columns:
                insert_columns = list(shared_columns)
                select_expressions = [f'"{column}"' for column in shared_columns]

                for required_column in ("criado_em", "atualizado_em"):
                    if required_column in target_columns and required_column not in legacy_columns:
                        insert_columns.append(required_column)
                        select_expressions.append("CURRENT_TIMESTAMP")

                insert_names = ", ".join(f'"{column}"' for column in insert_columns)
                select_names = ", ".join(select_expressions)
                connection.exec_driver_sql(
                    f'INSERT INTO tickets ({insert_names}) '
                    f'SELECT {select_names} FROM tickets_legacy'
                )

            connection.exec_driver_sql("DROP TABLE tickets_legacy")

    def _migrate_sync_run_columns(self) -> None:
        with self.engine.begin() as connection:
            columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(sync_runs)").fetchall()
            }
            for name in ("detalhes_consultados", "interacoes_recebidas"):
                if name not in columns:
                    connection.exec_driver_sql(
                        f"ALTER TABLE sync_runs ADD COLUMN {name} INTEGER NOT NULL DEFAULT 0"
                    )

    def session(self) -> Session:
        return self.Session()

    def upsert_ticket(self, session: Session, values: dict) -> tuple[Ticket, bool]:
        ticket_id = values["ticket_id"]
        ticket = session.get(Ticket, ticket_id)
        created = ticket is None
        if created:
            ticket = Ticket(**values)
            session.add(ticket)
        else:
            for key, value in values.items():
                setattr(ticket, key, value)
        return ticket, created

    def record_purchase_status_history(
        self,
        session: Session,
        ticket_id: str,
        status_from: str | None,
        status_to: str | None,
        changed_at: datetime | None,
        observed_at: datetime,
        source: str,
    ) -> bool:
        if status_to is None:
            return False
        existing = session.scalars(
            select(PurchaseStatusHistory).where(
                PurchaseStatusHistory.ticket_id == ticket_id,
                PurchaseStatusHistory.status_from == status_from,
                PurchaseStatusHistory.status_to == status_to,
                PurchaseStatusHistory.changed_at == changed_at,
            )
        ).first()
        if existing is not None:
            return False
        session.add(PurchaseStatusHistory(
            ticket_id=ticket_id,
            status_from=status_from,
            status_to=status_to,
            changed_at=changed_at,
            observed_at=observed_at,
            source=source,
        ))
        return True

    def set_tecnico_ativo(self, tecnico_id: str, ativo: bool) -> bool:
        with self.session() as session:
            tecnico = session.get(Tecnico, tecnico_id)
            if tecnico is None:
                return False
            tecnico.ativo = ativo
            session.commit()
            return True

    def list_tecnicos(self) -> list[Tecnico]:
        with self.session() as session:
            tecnicos = list(session.scalars(select(Tecnico).order_by(Tecnico.nome)).all())
            for tecnico in tecnicos:
                session.expunge(tecnico)
            return tecnicos

    def upsert_tecnico(self, session: Session, values: dict) -> tuple[Tecnico, bool]:
        tecnico_id = values["tecnico_id"]
        tecnico = session.get(Tecnico, tecnico_id)
        created = tecnico is None
        if created:
            tecnico = Tecnico(**values)
            session.add(tecnico)
        else:
            for key, value in values.items():
                setattr(tecnico, key, value)
        return tecnico, created

    def upsert_categoria(self, session: Session, values: dict) -> tuple[Categoria, bool]:
        categoria_id = values["categoria_id"]
        categoria = session.get(Categoria, categoria_id)
        created = categoria is None
        if created:
            categoria = Categoria(**values)
            session.add(categoria)
        else:
            for key, value in values.items():
                setattr(categoria, key, value)
        return categoria, created

    def replace_custom_field_definitions(self, session: Session, definitions: list[dict]) -> None:
        session.execute(delete(CustomFieldDefinition))
        session.add_all(CustomFieldDefinition(**definition) for definition in definitions)

    def replace_ticket_detail(self, session: Session, values: dict) -> None:
        ticket_id = values["ticket_id"]
        session.flush()

        session.execute(
            delete(TicketCustomFieldValue).where(TicketCustomFieldValue.ticket_id == ticket_id)
        )
        session.execute(delete(TicketReply).where(TicketReply.ticket_id == ticket_id))
        session.execute(delete(StaggeredTicket).where(StaggeredTicket.ticket_id == ticket_id))

        detail = session.get(TicketDetail, ticket_id)
        detail_values = {
            "first_reply_date": values["first_reply_date"],
            "parent_ticket_id": values["parent_ticket_id"],
            "tipo_infra": values["tipo_infra"],
            "tipo_sistema": values["tipo_sistema"],
            "consultado_em": datetime.now(timezone.utc).replace(tzinfo=None),
        }
        if detail is None:
            session.add(TicketDetail(ticket_id=ticket_id, **detail_values))
        else:
            for key, value in detail_values.items():
                setattr(detail, key, value)

        session.add_all(
            TicketCustomFieldValue(ticket_id=ticket_id, **field)
            for field in values["custom_field_values"]
        )
        session.add_all(
            TicketReply(ticket_id=ticket_id, **reply)
            for reply in values["replies"]
        )
        session.add_all(
            StaggeredTicket(ticket_id=ticket_id, **staggered)
            for staggered in values["staggered_tickets"]
        )

    def start_sync(self, tipo: str) -> SyncRun:
        with self.session() as session:
            run = SyncRun(tipo=tipo, status="running")
            session.add(run)
            session.commit()
            session.refresh(run)
            return run

    def finish_sync(
        self,
        run_id: int,
        status: str,
        received: int = 0,
        created: int = 0,
        updated: int = 0,
        error: str | None = None,
        details: int = 0,
        interactions: int = 0,
    ):
        with self.session() as session:
            run = session.get(SyncRun, run_id)
            if run is None:
                return
            run.status = status
            run.concluida_em = datetime.now(timezone.utc).replace(tzinfo=None)
            run.itens_recebidos = received
            run.itens_criados = created
            run.itens_atualizados = updated
            run.mensagem_erro = error
            run.detalhes_consultados = details
            run.interacoes_recebidas = interactions
            session.commit()

    def last_successful_sync(self) -> SyncRun | None:
        with self.session() as session:
            return session.scalar(
                select(SyncRun)
                .where(SyncRun.status == "success")
                .order_by(SyncRun.concluida_em.desc())
            )
