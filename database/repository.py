from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from database.models import Base, Categoria, SyncRun, Tecnico, Ticket


class Repository:
    def __init__(self, database_path: str | Path):
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{path.as_posix()}", future=True)
        self.Session = sessionmaker(self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)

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

    def start_sync(self, tipo: str) -> SyncRun:
        with self.session() as session:
            run = SyncRun(tipo=tipo, status="running")
            session.add(run)
            session.commit()
            session.refresh(run)
            return run

    def finish_sync(self, run_id: int, status: str, received: int = 0, created: int = 0, updated: int = 0, error: str | None = None):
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
            session.commit()

    def last_successful_sync(self) -> SyncRun | None:
        with self.session() as session:
            return session.scalar(
                select(SyncRun)
                .where(SyncRun.status == "success")
                .order_by(SyncRun.concluida_em.desc())
            )
