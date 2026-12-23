from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Ticket(Base):
    __tablename__ = "tickets"

    ticket_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    protocol: Mapped[str | None] = mapped_column(String(100))
    assunto: Mapped[str | None] = mapped_column(Text)
    mensagem: Mapped[str | None] = mapped_column(Text)
    situacao_id: Mapped[str | None] = mapped_column(String(50))
    situacao_nome: Mapped[str | None] = mapped_column(String(255))
    situacao_aplicada_em: Mapped[datetime | None] = mapped_column(DateTime)
    status_id: Mapped[str | None] = mapped_column(String(50))
    status_nome: Mapped[str | None] = mapped_column(String(255))
    status_aplicado_em: Mapped[datetime | None] = mapped_column(DateTime)
    categoria_id: Mapped[str | None] = mapped_column(String(50))
    categoria_nome: Mapped[str | None] = mapped_column(String(255))
    departamento_id: Mapped[str | None] = mapped_column(String(50))
    departamento_nome: Mapped[str | None] = mapped_column(String(255))
    tecnico_id: Mapped[str | None] = mapped_column(String(50))
    tecnico_nome: Mapped[str | None] = mapped_column(String(255))
    cliente_id: Mapped[str | None] = mapped_column(String(100))
    cliente_nome: Mapped[str | None] = mapped_column(String(255))
    cliente_email: Mapped[str | None] = mapped_column(String(255))
    organizacao_id: Mapped[str | None] = mapped_column(String(100))
    organizacao_nome: Mapped[str | None] = mapped_column(String(255))
    prioridade: Mapped[str | None] = mapped_column(String(50))
    data_abertura: Mapped[datetime | None] = mapped_column(DateTime)
    prazo: Mapped[datetime | None] = mapped_column(DateTime)
    data_fechamento: Mapped[datetime | None] = mapped_column(DateTime)
    ultima_atualizacao: Mapped[datetime | None] = mapped_column(DateTime)
    tempo_trabalho: Mapped[float | None] = mapped_column(Float)
    tempo_decorrido: Mapped[float | None] = mapped_column(Float)
    custo_hora: Mapped[float | None] = mapped_column(Float)
    custo_hora_extra: Mapped[float | None] = mapped_column(Float)
    custo_final: Mapped[float | None] = mapped_column(Float)
    custo_gross: Mapped[float | None] = mapped_column(Float)
    avaliacao_problema_resolvido: Mapped[bool | None] = mapped_column(Boolean)
    avaliacao_nota: Mapped[float | None] = mapped_column(Float)
    sla_status: Mapped[str | None] = mapped_column(String(50))
    tempo_resolucao: Mapped[float | None] = mapped_column(Float)
    dados_originais: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class Tecnico(Base):
    __tablename__ = "tecnicos"

    tecnico_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    nome: Mapped[str] = mapped_column(String(255))
    equipe: Mapped[str | None] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class Categoria(Base):
    __tablename__ = "categorias"

    categoria_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    nome: Mapped[str] = mapped_column(String(255))
    categoria_pai_id: Mapped[str | None] = mapped_column(String(100))
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tipo: Mapped[str] = mapped_column(String(20))
    iniciada_em: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    concluida_em: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20), default="running")
    itens_recebidos: Mapped[int] = mapped_column(Integer, default=0)
    itens_criados: Mapped[int] = mapped_column(Integer, default=0)
    itens_atualizados: Mapped[int] = mapped_column(Integer, default=0)
    mensagem_erro: Mapped[str | None] = mapped_column(Text)
    detalhes_consultados: Mapped[int] = mapped_column(Integer, default=0)
    interacoes_recebidas: Mapped[int] = mapped_column(Integer, default=0)


class CustomFieldDefinition(Base):
    __tablename__ = "custom_field_definitions"

    field_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    label: Mapped[str] = mapped_column(String(255))
    type: Mapped[int | None] = mapped_column(Integer)
    options_json: Mapped[str | None] = mapped_column(Text)
    operation_json: Mapped[str | None] = mapped_column(Text)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


class TicketCustomFieldValue(Base):
    __tablename__ = "ticket_custom_field_values"

    ticket_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), primary_key=True
    )
    field_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    contexto: Mapped[str] = mapped_column(String(20), primary_key=True)
    label: Mapped[str | None] = mapped_column(String(255))
    value: Mapped[str | None] = mapped_column(Text)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


class TicketReply(Base):
    __tablename__ = "ticket_replies"

    ticket_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), primary_key=True
    )
    reply_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    sender_type: Mapped[str] = mapped_column(String(1), index=True)
    date: Mapped[datetime] = mapped_column(DateTime, index=True)


class PurchaseStatusHistory(Base):
    __tablename__ = "purchase_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), index=True
    )
    status_from: Mapped[str | None] = mapped_column(String(255))
    status_to: Mapped[str | None] = mapped_column(String(255))
    changed_at: Mapped[datetime | None] = mapped_column(DateTime)
    observed_at: Mapped[datetime] = mapped_column(DateTime)
    source: Mapped[str] = mapped_column(String(50))


class TicketDetail(Base):
    __tablename__ = "ticket_details"

    ticket_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), primary_key=True
    )
    first_reply_date: Mapped[datetime | None] = mapped_column(DateTime)
    parent_ticket_id: Mapped[str | None] = mapped_column(String(100))
    tipo_infra: Mapped[bool] = mapped_column(Boolean, default=False)
    tipo_sistema: Mapped[bool] = mapped_column(Boolean, default=False)
    consultado_em: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


class StaggeredTicket(Base):
    __tablename__ = "staggered_tickets"

    ticket_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("tickets.ticket_id", ondelete="CASCADE"), primary_key=True
    )
    staggered_ticket_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    protocol: Mapped[str | None] = mapped_column(String(100))
    subject: Mapped[str | None] = mapped_column(Text)
