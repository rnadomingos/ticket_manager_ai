from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Iterable

import pandas as pd
from sqlalchemy import func, select

from database.models import Tecnico, Ticket, TicketDetail, TicketReply
from database.repository import Repository
from config.compras import (
    PURCHASE_CATEGORIES,
    PURCHASE_KEYWORDS,
    PURCHASE_STATUS_KEYWORDS,
    PURCHASE_STATUS_PHASES,
)
from config.sla import SLA_ATTENDANCE_HOURS, SLA_RESOLUTION_HOURS


@dataclass(frozen=True)
class DashboardFilters:
    start_date: date
    end_date: date
    tecnico: str | list[str] | None = None
    categoria: str | list[str] | None = None
    prioridade: str | list[str] | None = None
    situacao_status: str | list[str] | None = None
    situacao: str | list[str] | None = None
    status: str | list[str] | None = None
    tecnicos: list[str] | None = None
    categorias: list[str] | None = None
    prioridades: list[str] | None = None
    situacoes: list[str] | None = None
    statuses: list[str] | None = None
    # Blueprint 16 (Sprint 10): departamento, etapa do fluxo e protocolo.
    departamento: str | list[str] | None = None
    departamentos: list[str] | None = None
    etapas: list[str] | None = None
    protocolo: str | None = None

# ---------------------------------------------------------------------------
# Etapas do fluxo (Blueprint 16, seção 7.5)
#
# Situação é definida automaticamente pelo TomTicket; Status é definido
# manualmente pelos técnicos (30 status configurados, opcional e divergente
# da Situação). A etapa é derivada combinando os dois campos, nesta
# precedência: Situação terminal > Status manual mapeado > Situação de
# interação (quando o Status está em branco). Status não mapeado vira
# "Não classificado" e nunca some do recorte.
# ---------------------------------------------------------------------------

SEM_TECNICO = "Sem técnico"

ETAPAS_FLUXO = (
    "Novo/Triagem",
    "Em atendimento",
    "Aguardando cliente",
    "Aguardando terceiros",
    "Fechado",
)

ETAPA_NAO_CLASSIFICADO = "Não classificado"
ETAPA_CANCELADA = "Cancelada"

# Opções do filtro global de etapa: as cinco etapas, o estado terminal
# separado e o agrupamento de status ainda não mapeados.
ETAPAS_FILTRO = (*ETAPAS_FLUXO, ETAPA_CANCELADA, ETAPA_NAO_CLASSIFICADO)

_STATUS_ETAPA = {
    # Novo/Triagem
    "atendente vinculado": "Novo/Triagem",
    "vinculado": "Novo/Triagem",
    # Em atendimento (inclui Stand-by como pausa interna, Preparação-* e
    # Solucionado como subestado "resolvido aguardando validação do cliente")
    "em andamento": "Em atendimento",
    "aguardando atualização": "Em atendimento",
    "stand-by": "Em atendimento",
    "solucionado": "Em atendimento",
    "preparação - aguarda configuração": "Em atendimento",
    "preparação - acessos criados": "Em atendimento",
    "preparação - aguarda validação": "Em atendimento",
    "preparação - aguarda entrega de máquina nova": "Em atendimento",
    "compras - 1 especificação técnica": "Em atendimento",
    "compras - 7 preparação / instalação": "Em atendimento",
    "compras - 8 entrega": "Em atendimento",
    # Aguardando cliente
    "aguarda cliente": "Aguardando cliente",
    # Aguardando terceiros (Aguarda Visita - * entra por prefixo)
    "dependência de terceiros": "Aguardando terceiros",
    "compras - 2 cotação": "Aguardando terceiros",
    "compras - 3 wise / solicitação de compra": "Aguardando terceiros",
    "compras - 4 pool de compras": "Aguardando terceiros",
    "compras - 5 compra efetivada": "Aguardando terceiros",
    "compras - 6 recebido": "Aguardando terceiros",
}

_SITUACOES_TERMINAIS = {
    "finalizada": "Fechado",
    "finalizado": "Fechado",
    "cancelada": ETAPA_CANCELADA,
    "cancelado": ETAPA_CANCELADA,
}

_SITUACOES_AGUARDANDO_CLIENTE = {
    "aguardando resposta do cliente",
    "respondido pelo atendente",
}

_SITUACOES_AGUARDANDO_ATENDENTE = {
    "aguardando resposta do atendente",
    "respondido pelo cliente",
}


def _normalizar_texto(value: str | None) -> str:
    return (value or "").strip().casefold()


def etapa_fluxo(situacao: str | None, status: str | None) -> str:
    """Deriva a etapa do fluxo a partir de Situação (automática) e Status (manual).

    Precedência do Blueprint 16 (seção 7.5):
    1. Situação terminal (Finalizada/Cancelada) define a etapa terminal;
    2. Status manual mapeado define a etapa operacional;
    3. Status em branco usa a Situação de interação para distinguir espera
       de cliente e espera de atendente; sem sinal de interação, Novo/Triagem.
    Status preenchido e não mapeado retorna "Não classificado".
    """
    situacao_normalizada = _normalizar_texto(situacao)
    terminal = _SITUACOES_TERMINAIS.get(situacao_normalizada)
    if terminal is not None:
        return terminal

    status_normalizado = _normalizar_texto(status)
    if status_normalizado:
        etapa = _STATUS_ETAPA.get(status_normalizado)
        if etapa is not None:
            return etapa
        if status_normalizado.startswith("aguarda visita"):
            return "Aguardando terceiros"
        return ETAPA_NAO_CLASSIFICADO

    if situacao_normalizada in _SITUACOES_AGUARDANDO_CLIENTE:
        return "Aguardando cliente"
    if situacao_normalizada in _SITUACOES_AGUARDANDO_ATENDENTE:
        return "Em atendimento"
    return "Novo/Triagem"


def etapa_do_chamado(ticket: Ticket) -> str:
    """Etapa do fluxo de um chamado, a partir de situação e status persistidos."""
    return etapa_fluxo(ticket.situacao_nome, ticket.status_nome)



def default_filters(today: date | None = None) -> DashboardFilters:
    end = today or date.today()
    return DashboardFilters(start_date=end - timedelta(days=29), end_date=end)


def load_tickets(repository: Repository, filters: DashboardFilters) -> list[Ticket]:
    """Carrega a **população operacional do período** (Blueprint 16, seção 5).

    Contrato da população: chamados abertos de qualquer idade
    (``data_fechamento IS NULL`` e abertura até o fim do período) somados aos
    chamados fechados dentro do período. Cada componente declara de qual
    subconjunto deriva seu número (Coorte do período, Backlog atual ou
    Histórico) por meio do selo de escopo.

    Filtros de dimensão combinam com AND; valores dentro da dimensão, com OR.
    Seleção vazia significa todos os valores da dimensão. Chamados sem
    técnico só entram quando a opção explícita "Sem técnico" está selecionada
    ou quando nenhum técnico está selecionado (seção 7.4).
    """
    start = datetime.combine(filters.start_date, time.min)
    end = datetime.combine(filters.end_date, time.max)

    with repository.session() as session:
        statement = select(Ticket).where(
            (Ticket.data_fechamento.is_(None) & (Ticket.data_abertura <= end))
            | ((Ticket.data_fechamento >= start) & (Ticket.data_fechamento <= end))
        )
        tecnicos = filters.tecnicos if filters.tecnicos is not None else (
            [filters.tecnico] if isinstance(filters.tecnico, str) and filters.tecnico != "Todos" else None
        )
        categorias = filters.categorias if filters.categorias is not None else (
            [filters.categoria] if isinstance(filters.categoria, str) and filters.categoria != "Todas" else None
        )
        situacoes = filters.situacoes if filters.situacoes is not None else (
            [filters.situacao] if isinstance(filters.situacao, str) and filters.situacao != "Todas" else None
        )
        statuses = filters.statuses if filters.statuses is not None else (
            [filters.status] if isinstance(filters.status, str) and filters.status not in (None, "Todos") else None
        )

        if tecnicos:
            # Blueprint 16 (seção 7.4): sem técnico só entra com a opção
            # explícita "Sem técnico" selecionada.
            named_technicians = [nome for nome in tecnicos if nome != SEM_TECNICO]
            technician_conditions = []
            if named_technicians:
                technician_conditions.append(Ticket.tecnico_nome.in_(named_technicians))
            if SEM_TECNICO in tecnicos:
                technician_conditions.append(
                    Ticket.tecnico_nome.is_(None)
                    | (func.trim(Ticket.tecnico_nome) == "")
                )
            if technician_conditions:
                condition = technician_conditions[0]
                for extra in technician_conditions[1:]:
                    condition = condition | extra
                statement = statement.where(condition)
        if categorias:
            statement = statement.where(Ticket.categoria_nome.in_(categorias))
        prioridades = filters.prioridades if filters.prioridades is not None else (
            [filters.prioridade] if isinstance(filters.prioridade, str) and filters.prioridade != "Todas" else None
        )
        if prioridades:
            reverse_priority = {"Baixa": "1", "Média": "2", "Alta": "3", "Crítica": "4"}
            priority_values = []
            for prioridade in prioridades:
                priority_code = reverse_priority.get(prioridade, prioridade)
                priority_label = {"1": "Baixa", "2": "Média", "3": "Alta", "4": "Crítica"}.get(priority_code, prioridade)
                priority_values.extend([priority_code, priority_label])
            statement = statement.where(Ticket.prioridade.in_(sorted(set(priority_values))))
        if isinstance(filters.situacao_status, str) and filters.situacao_status != "Todas":
            statement = statement.where(
                (Ticket.situacao_nome == filters.situacao_status)
                | (Ticket.status_nome == filters.situacao_status)
            )
        if isinstance(filters.situacao_status, list) and filters.situacao_status:
            statement = statement.where(
                Ticket.situacao_nome.in_(filters.situacao_status)
            )
        if situacoes:
            statement = statement.where(Ticket.situacao_nome.in_(situacoes))
        if statuses:
            statement = statement.where(Ticket.status_nome.in_(statuses))
        departamentos = filters.departamentos if filters.departamentos is not None else (
            [filters.departamento] if isinstance(filters.departamento, str) and filters.departamento != "Todos" else None
        )
        if departamentos:
            statement = statement.where(Ticket.departamento_nome.in_(departamentos))
        protocolo = (filters.protocolo or "").strip()
        if protocolo:
            statement = statement.where(
                func.lower(func.coalesce(Ticket.protocol, "")).like(f"%{protocolo.casefold()}%")
            )
        tickets = list(session.scalars(statement).all())
    if filters.etapas:
        # A etapa é derivada de Situação + Status (seção 7.5), não é coluna.
        etapas_selecionadas = set(filters.etapas)
        tickets = [ticket for ticket in tickets if etapa_do_chamado(ticket) in etapas_selecionadas]
    return tickets


def load_filter_options(repository: Repository) -> dict[str, list[str]]:
    with repository.session() as session:
        tickets = list(session.scalars(select(Ticket)).all())
        tecnicos = list(session.scalars(select(Tecnico).order_by(Tecnico.nome)).all())

    def options(values: Iterable[str | None]) -> list[str]:
        unique = sorted({value.strip() for value in values if value and value.strip()}, key=str.casefold)
        return unique

    active_names = [tecnico.nome for tecnico in tecnicos if tecnico.nome and tecnico.ativo]
    if not tecnicos:
        active_names = options(ticket.tecnico_nome for ticket in tickets)
    inactive_names = [tecnico.nome for tecnico in tecnicos if tecnico.nome and not tecnico.ativo]
    catalog_names = {tecnico.nome for tecnico in tecnicos if tecnico.nome}
    names_without_registration = sorted(
        {ticket.tecnico_nome.strip() for ticket in tickets if ticket.tecnico_nome and ticket.tecnico_nome.strip() and ticket.tecnico_nome.strip() not in catalog_names},
        key=str.casefold,
    )
    return {
        "tecnicos": [tecnico.nome for tecnico in tecnicos if tecnico.nome]
        or options(ticket.tecnico_nome for ticket in tickets),
        "tecnicos_ativos": active_names,
        "tecnicos_inativos": inactive_names,
        "tecnicos_sem_cadastro": names_without_registration,
        "categorias": options(ticket.categoria_nome for ticket in tickets),
        "departamentos": options(ticket.departamento_nome for ticket in tickets),
        "etapas": list(ETAPAS_FILTRO),
        "prioridades": [translate_priority(value) for value in options(ticket.prioridade for ticket in tickets)],
        "situacoes": options(ticket.situacao_nome for ticket in tickets),
        "status": options(ticket.status_nome for ticket in tickets),
        "situacoes_status": sorted(
            {
                value.strip()
                for ticket in tickets
                for value in (ticket.situacao_nome, ticket.status_nome)
                if value and value.strip()
            },
            key=str.casefold,
        ),
    }


def translate_priority(value: str | int | None) -> str:
    mapping = {"1": "Baixa", "2": "Média", "3": "Alta", "4": "Crítica"}
    if value is None:
        return "Sem prioridade"
    text = str(value).strip()
    return mapping.get(text, text or "Sem prioridade")


def count_open(tickets: Iterable[Ticket]) -> int:
    return sum(ticket.data_fechamento is None for ticket in tickets)


def count_resolved(tickets: Iterable[Ticket]) -> int:
    return sum(ticket.data_fechamento is not None for ticket in tickets)


def average_resolution(tickets: Iterable[Ticket]) -> float | None:
    values = [
        ticket.tempo_resolucao
        for ticket in tickets
        if ticket.data_fechamento is not None
        and ticket.tempo_resolucao is not None
    ]
    return sum(values) / len(values) if values else None


AGING_BUCKETS = (
    (0, 7, "0-7 dias"),
    (8, 15, "8-15 dias"),
    (16, 30, "16-30 dias"),
    (31, 60, "31-60 dias"),
    (61, None, "Mais de 60 dias"),
)

# Buckets exclusivos do Dashboard Aging (Sprint 4). Os buckets acima continuam
# atendendo os componentes entregues na Sprint 2.
AGING_DASHBOARD_BUCKETS = (
    (0, 7, "0 a 7 dias"),
    (8, 30, "8 a 30 dias"),
    (31, 60, "31 a 60 dias"),
    (61, 90, "61 a 90 dias"),
    (91, 180, "91 a 180 dias"),
    (181, None, "Acima de 180 dias"),
)


def ticket_age_days(ticket: Ticket, reference: date) -> int | None:
    if ticket.data_fechamento is not None or ticket.data_abertura is None:
        return None
    return max((reference - ticket.data_abertura.date()).days, 0)


def aging_distribution(tickets: Iterable[Ticket], reference: date) -> dict[str, int]:
    distribution = {label: 0 for _, _, label in AGING_BUCKETS}
    for ticket in tickets:
        age = ticket_age_days(ticket, reference)
        if age is None:
            continue
        for minimum, maximum, label in AGING_BUCKETS:
            if age >= minimum and (maximum is None or age <= maximum):
                distribution[label] += 1
                break
    return distribution


def aging_dashboard_distribution(tickets: Iterable[Ticket], reference: date) -> dict[str, int]:
    """Distribui o backlog aberto nas faixas aprovadas para a Sprint 4."""
    distribution = {label: 0 for _, _, label in AGING_DASHBOARD_BUCKETS}
    for ticket in tickets:
        age = ticket_age_days(ticket, reference)
        if age is None:
            continue
        for minimum, maximum, label in AGING_DASHBOARD_BUCKETS:
            if age >= minimum and (maximum is None or age <= maximum):
                distribution[label] += 1
                break
    return distribution


def aging_dashboard_summary(tickets: Iterable[Ticket], reference: date) -> dict[str, int | float | None]:
    ages = [age for ticket in tickets if (age := ticket_age_days(ticket, reference)) is not None]
    return {
        "aging_medio": sum(ages) / len(ages) if ages else None,
        "aging_maximo": max(ages) if ages else None,
        "alerta_amarelo": sum(90 < age <= 180 for age in ages),
        "alerta_vermelho": sum(age > 180 for age in ages),
    }


def _aging_dimension(ticket: Ticket, attribute: str, empty_label: str) -> str:
    value = getattr(ticket, attribute)
    return value.strip() if value and value.strip() else empty_label


def aging_stacked_by_technician(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    """Quantidade por faixa para cada técnico, ordenada por backlog crítico."""
    rows: dict[str, dict[str, int | float]] = {}
    labels = [label for _, _, label in AGING_DASHBOARD_BUCKETS]
    for ticket in tickets:
        age = ticket_age_days(ticket, reference)
        if age is None:
            continue
        technician = _aging_dimension(ticket, "tecnico_nome", "Sem técnico")
        row = rows.setdefault(technician, {"tecnico": technician, "aging_medio": 0.0, "_idade_total": 0, "_total": 0})
        row["_idade_total"] += age
        row["_total"] += 1
        for minimum, maximum, label in AGING_DASHBOARD_BUCKETS:
            if age >= minimum and (maximum is None or age <= maximum):
                row[label] = int(row.get(label, 0)) + 1
                break

    result = []
    for row in rows.values():
        row["aging_medio"] = row["_idade_total"] / row["_total"]
        for label in labels:
            row.setdefault(label, 0)
        result.append({key: value for key, value in row.items() if not key.startswith("_")})
    columns = ["tecnico", "aging_medio", *labels]
    return pd.DataFrame(result, columns=columns).sort_values(
        ["Acima de 180 dias", "91 a 180 dias", "aging_medio", "tecnico"],
        ascending=[False, False, False, True],
        key=lambda column: column.str.casefold() if column.name == "tecnico" else column,
        ignore_index=True,
    )


def aging_category_technician_heatmap(
    tickets: Iterable[Ticket], reference: date, minimum_age: int = 90
) -> pd.DataFrame:
    """Matriz categoria x técnico para chamados estritamente acima da idade mínima."""
    values: dict[tuple[str, str], int] = {}
    for ticket in tickets:
        age = ticket_age_days(ticket, reference)
        if age is None or age <= minimum_age:
            continue
        category = _aging_dimension(ticket, "categoria_nome", "Sem categoria")
        technician = _aging_dimension(ticket, "tecnico_nome", "Sem técnico")
        values[(category, technician)] = values.get((category, technician), 0) + 1

    categories = sorted({category for category, _ in values}, key=str.casefold)
    technicians = sorted({technician for _, technician in values}, key=str.casefold)
    return pd.DataFrame(
        [[values.get((category, technician), 0) for technician in technicians] for category in categories],
        index=categories,
        columns=technicians,
    )


def aging_ranking(tickets: Iterable[Ticket], reference: date) -> list[tuple[Ticket, int]]:
    ranked = [
        (ticket, age)
        for ticket in tickets
        if (age := ticket_age_days(ticket, reference)) is not None
    ]
    return sorted(ranked, key=lambda item: (-item[1], item[0].ticket_id))


def sla_evaluations(
    tickets: Iterable[Ticket],
    first_replies: dict[str, datetime | None],
    start: date,
    end: date,
) -> pd.DataFrame:
    """Avalia SLA em horas corridas; chamados abertos pendentes ficam Em curso."""
    rows = []
    for ticket in tickets:
        opened = ticket.data_abertura
        reply = first_replies.get(ticket.ticket_id)
        closed = ticket.data_fechamento
        attendance_result = None
        resolution_result = None
        attendance_hours = None
        resolution_hours = None

        if opened is None:
            attendance_result = resolution_result = "Dados insuficientes"
        else:
            if reply is None:
                attendance_result = "Em curso" if closed is None else "Dados insuficientes"
            elif reply < opened:
                attendance_result = "Dados insuficientes"
            else:
                attendance_hours = (reply - opened).total_seconds() / 3600
                if start <= reply.date() <= end:
                    attendance_result = "OK" if attendance_hours <= SLA_ATTENDANCE_HOURS else "NOK"

            if closed is None:
                resolution_result = "Em curso"
            elif closed < opened:
                resolution_result = "Dados insuficientes"
            else:
                resolution_hours = (closed - opened).total_seconds() / 3600
                if start <= closed.date() <= end:
                    resolution_result = "OK" if resolution_hours <= SLA_RESOLUTION_HOURS else "NOK"

        rows.append({
            "ticket_id": ticket.ticket_id,
            "protocolo": ticket.protocol or "",
            "tecnico": _aging_dimension(ticket, "tecnico_nome", "Sem técnico"),
            "categoria": _aging_dimension(ticket, "categoria_nome", "Sem categoria"),
            "abertura": opened,
            "primeira_resposta": reply,
            "fechamento": closed,
            "horas_atendimento": attendance_hours,
            "horas_resolucao": resolution_hours,
            "resultado_atendimento": attendance_result,
            "resultado_resolucao": resolution_result,
        })
    return pd.DataFrame(rows)


def sla_summary(evaluations: pd.DataFrame, result_column: str) -> dict[str, int | float | None]:
    results = evaluations[result_column] if result_column in evaluations else pd.Series(dtype="object")
    ok = int((results == "OK").sum())
    nok = int((results == "NOK").sum())
    evaluated = ok + nok
    return {
        "ok": ok,
        "nok": nok,
        "avaliados": evaluated,
        "percentual": ok / evaluated * 100 if evaluated else None,
        "em_curso": int((results == "Em curso").sum()),
        "dados_insuficientes": int((results == "Dados insuficientes").sum()),
    }


def sla_by_dimension(evaluations: pd.DataFrame, dimension: str) -> pd.DataFrame:
    rows = []
    for name, group in evaluations.groupby(dimension, dropna=False):
        attendance = sla_summary(group, "resultado_atendimento")
        resolution = sla_summary(group, "resultado_resolucao")
        rows.append({
            dimension: name,
            "sla_atendimento": attendance["percentual"],
            "atendimento_avaliados": attendance["avaliados"],
            "sla_resolucao": resolution["percentual"],
            "resolucao_avaliados": resolution["avaliados"],
            "violacoes": attendance["nok"] + resolution["nok"],
            "em_curso": attendance["em_curso"] + resolution["em_curso"],
            "dados_insuficientes": attendance["dados_insuficientes"] + resolution["dados_insuficientes"],
        })
    return pd.DataFrame(rows)


def sla_monthly_trend(evaluations: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for event_column, result_column, output_column in (
        ("primeira_resposta", "resultado_atendimento", "sla_atendimento"),
        ("fechamento", "resultado_resolucao", "sla_resolucao"),
    ):
        events = evaluations[evaluations[result_column].isin(["OK", "NOK"])].dropna(subset=[event_column]).copy()
        if events.empty:
            continue
        events["mes"] = events[event_column].map(lambda value: date(value.year, value.month, 1))
        for month, group in events.groupby("mes"):
            summary = sla_summary(group, result_column)
            rows.append({"mes": month, "tipo": output_column, "percentual": summary["percentual"]})
    return pd.DataFrame(rows, columns=["mes", "tipo", "percentual"])


def demand_cohort(tickets: Iterable[Ticket], start: date, end: date) -> list[Ticket]:
    """Chamados cuja origem (data de abertura) pertence ao período informado."""
    return [
        ticket for ticket in tickets
        if ticket.data_abertura is not None and start <= ticket.data_abertura.date() <= end
    ]


def demand_distribution(
    tickets: Iterable[Ticket], attribute: str, empty_label: str
) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        name = _aging_dimension(ticket, attribute, empty_label)
        distribution[name] = distribution.get(name, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: (-item[1], item[0].casefold())))


def demand_pareto(tickets: Iterable[Ticket]) -> pd.DataFrame:
    distribution = demand_distribution(tickets, "categoria_nome", "Sem categoria")
    total = sum(distribution.values())
    accumulated = 0
    rows = []
    for category, volume in distribution.items():
        accumulated += volume
        share = volume / total * 100 if total else None
        rows.append({
            "categoria": category,
            "volume": volume,
            "representatividade": share,
            "acumulado": accumulated / total * 100 if total else None,
        })
    return pd.DataFrame(rows, columns=["categoria", "volume", "representatividade", "acumulado"])


def _month_starts(start: date, end: date) -> list[date]:
    months = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append(date(year, month, 1))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def demand_monthly_series(
    tickets: Iterable[Ticket], start: date, end: date, top_limit: int = 10
) -> pd.DataFrame:
    ticket_list = list(tickets)
    distribution = demand_distribution(ticket_list, "categoria_nome", "Sem categoria")
    top_categories = list(distribution)[:top_limit]
    other_categories = set(distribution) - set(top_categories)
    categories = [*top_categories, *( ["Outras categorias"] if other_categories else [])]
    counts = {(month, category): 0 for month in _month_starts(start, end) for category in categories}
    for ticket in ticket_list:
        if ticket.data_abertura is None:
            continue
        month = date(ticket.data_abertura.year, ticket.data_abertura.month, 1)
        category = _aging_dimension(ticket, "categoria_nome", "Sem categoria")
        target = "Outras categorias" if category in other_categories else category
        if (month, target) in counts:
            counts[(month, target)] += 1
    return pd.DataFrame(
        [{"mes": month, "categoria": category, "volume": volume} for (month, category), volume in counts.items()],
        columns=["mes", "categoria", "volume"],
    )


def demand_monthly_growth(tickets: Iterable[Ticket], start: date, end: date) -> pd.DataFrame:
    totals = {month: 0 for month in _month_starts(start, end)}
    for ticket in tickets:
        if ticket.data_abertura is not None:
            month = date(ticket.data_abertura.year, ticket.data_abertura.month, 1)
            if month in totals:
                totals[month] += 1
    previous = None
    rows = []
    for month, volume in totals.items():
        growth = None if previous in (None, 0) else (volume - previous) / previous * 100
        rows.append({"mes": month, "volume": volume, "crescimento": growth})
        previous = volume
    frame = pd.DataFrame(rows, columns=["mes", "volume", "crescimento"])
    frame["crescimento"] = frame["crescimento"].astype(object).where(frame["crescimento"].notna(), None)
    return frame


def demand_summary(tickets: Iterable[Ticket], start: date, end: date) -> dict[str, int | float | str | None]:
    ticket_list = list(tickets)
    categories = demand_distribution(ticket_list, "categoria_nome", "Sem categoria")
    growth = demand_monthly_growth(ticket_list, start, end)
    last_growth = growth.iloc[-1]["crescimento"] if not growth.empty else None
    return {
        "total": len(ticket_list),
        "categorias_distintas": len(categories),
        "categoria_lider": next(iter(categories), None),
        "volume_categoria_lider": next(iter(categories.values()), 0),
        "crescimento_mensal": None if pd.isna(last_growth) else float(last_growth),
    }


def is_purchase_ticket(ticket: Ticket) -> bool:
    category = (ticket.categoria_nome or "").strip().casefold()
    status = (ticket.status_nome or "").strip().casefold()

    if any(category == item.casefold() for item in PURCHASE_CATEGORIES):
        return True
    if status.startswith("compras -"):
        return True
    if any(status == keyword.casefold() for keyword in PURCHASE_STATUS_KEYWORDS):
        return True
    return False


def purchase_phase(ticket: Ticket) -> str:
    status = (ticket.status_nome or "").strip()
    for prefix, phase in PURCHASE_STATUS_PHASES:
        if status.casefold().startswith(prefix.casefold()):
            return phase
    if status.casefold() in {item.casefold() for item in PURCHASE_STATUS_KEYWORDS}:
        return "Entrega"
    if status:
        return "Sem fase definida"
    return "Sem fase definida"


def purchase_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        if not is_purchase_ticket(ticket):
            continue
        phase = purchase_phase(ticket)
        distribution[phase] = distribution.get(phase, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: item[0].casefold()))


def purchase_cohort(
    tickets: Iterable[Ticket],
    start: date,
    end: date,
    *,
    include_closed: bool = False,
) -> list[Ticket]:
    by_id: dict[str, Ticket] = {}
    for ticket in tickets:
        if not is_purchase_ticket(ticket):
            continue
        if include_closed:
            event = ticket.data_fechamento
        else:
            event = ticket.data_abertura
        if event is None:
            continue
        event_date = event.date()
        if not (start <= event_date <= end):
            continue
        if not include_closed:
            if ticket.data_fechamento is not None:
                continue
            if (ticket.situacao_nome or "").strip().casefold() in {"finalizado", "cancelado"}:
                continue
        by_id.setdefault(ticket.ticket_id, ticket)
    return list(by_id.values())


def purchase_summary(tickets: Iterable[Ticket], reference: date) -> dict[str, int | float | None]:
    open_tickets = [
        ticket for ticket in tickets
        if ticket.data_fechamento is None
        and (ticket.situacao_nome or "").strip().casefold() not in {"finalizado", "cancelado"}
        and is_purchase_ticket(ticket)
    ]
    ages = [age for ticket in open_tickets if (age := ticket_age_days(ticket, reference)) is not None]
    overdue = sum(
        1 for ticket in open_tickets
        if ticket.prazo is not None and ticket.prazo.date() < reference
    )
    no_prazo = sum(1 for ticket in open_tickets if ticket.prazo is None)
    phase_times: list[float] = []
    insufficient = 0
    for ticket in open_tickets:
        if ticket.status_aplicado_em is None:
            insufficient += 1
            continue
        applied = ticket.status_aplicado_em.date()
        if applied <= reference:
            phase_times.append(float((reference - applied).days))
    return {
        "compras_abertas": len(open_tickets),
        "compras_vencidas": overdue,
        "compras_sem_prazo": no_prazo,
        "age_medio": sum(ages) / len(ages) if ages else None,
        "age_mediano": float(pd.Series(ages).median()) if ages else None,
        "tempo_medio_fase": sum(phase_times) / len(phase_times) if phase_times else None,
        "tempo_mediano_fase": float(pd.Series(phase_times).median()) if phase_times else None,
        "dados_insuficientes_fase": insufficient,
        "sem_atualizacao_7d": without_recent_update(open_tickets, reference, 7),
    }


def purchase_aging_distribution(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for ticket in tickets:
        if ticket.data_fechamento is not None or not is_purchase_ticket(ticket):
            continue
        age = ticket_age_days(ticket, reference)
        if age is None:
            continue
        if age <= 7:
            faixa = "0-7 dias"
        elif age <= 15:
            faixa = "8-15 dias"
        elif age <= 30:
            faixa = "16-30 dias"
        elif age <= 60:
            faixa = "31-60 dias"
        else:
            faixa = "Mais de 60 dias"
        rows.append({"faixa": faixa, "chamados": 1})
    if not rows:
        return pd.DataFrame(columns=["faixa", "chamados"])
    return pd.DataFrame(rows).groupby("faixa", as_index=False).sum()


def purchase_phase_timing(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    grouped: dict[str, list[float]] = {}
    for ticket in tickets:
        if ticket.data_fechamento is not None or not is_purchase_ticket(ticket):
            continue
        if ticket.status_aplicado_em is None:
            continue
        applied = ticket.status_aplicado_em.date()
        if applied > reference:
            continue
        phase = purchase_phase(ticket)
        grouped.setdefault(phase, []).append(float((reference - applied).days))
    rows = []
    for phase, values in grouped.items():
        rows.append({
            "fase": phase,
            "chamados": len(values),
            "tempo_medio": sum(values) / len(values),
            "tempo_mediano": float(pd.Series(values).median()),
            "tempo_maximo": max(values),
        })
    return pd.DataFrame(rows, columns=["fase", "chamados", "tempo_medio", "tempo_mediano", "tempo_maximo"])


def aging_summary(tickets: Iterable[Ticket], reference: date) -> dict[str, int | float | None]:
    ages = [age for ticket in tickets if (age := ticket_age_days(ticket, reference)) is not None]
    return {
        "abertos_30_dias": sum(age > 30 for age in ages),
        "abertos_60_dias": sum(age > 60 for age in ages),
        "idade_media": sum(ages) / len(ages) if ages else None,
        "idade_mediana": float(pd.Series(ages).median()) if ages else None,
        "idade_maxima": max(ages) if ages else None,
    }


def without_recent_update(tickets: Iterable[Ticket], reference: date, days: int = 7) -> int:
    cutoff = datetime.combine(reference - timedelta(days=days), time.max)
    count = 0
    for ticket in tickets:
        if ticket.data_fechamento is not None:
            continue
        evidence = ticket.ultima_atualizacao or ticket.status_aplicado_em
        if evidence is not None and evidence <= cutoff:
            count += 1
    return count


def average_satisfaction(tickets: Iterable[Ticket]) -> float | None:
    values = [
        ticket.avaliacao_nota
        for ticket in tickets
        if ticket.data_fechamento is not None and ticket.avaliacao_nota is not None
    ]
    return sum(values) / len(values) if values else None


def sla_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        if ticket.sla_status and ticket.sla_status.strip():
            status = ticket.sla_status.strip()
            distribution[status] = distribution.get(status, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: item[0].casefold()))


def category_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        name = ticket.categoria_nome.strip() if ticket.categoria_nome and ticket.categoria_nome.strip() else "Sem categoria"
        distribution[name] = distribution.get(name, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: item[0].casefold()))


def department_protocol_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    protocols_by_department: dict[str, set[str]] = {}
    for ticket in tickets:
        protocol = ticket.protocol.strip() if ticket.protocol else ""
        if not protocol:
            continue
        department = (
            ticket.departamento_nome.strip()
            if ticket.departamento_nome and ticket.departamento_nome.strip()
            else "Sem departamento"
        )
        protocols_by_department.setdefault(department, set()).add(protocol)
    return {
        department: len(protocols)
        for department, protocols in sorted(
            protocols_by_department.items(), key=lambda item: item[0].casefold()
        )
    }


def executive_entity_counts(tickets: Iterable[Ticket]) -> dict[str, int]:
    values: dict[str, set[str]] = {
        "Protocolo": set(),
        "Cliente": set(),
        "Categoria": set(),
        "Departamento": set(),
    }
    for ticket in tickets:
        dimensions = (
            ("Protocolo", ticket.protocol),
            ("Cliente", ticket.cliente_nome),
            ("Categoria", ticket.categoria_nome),
            ("Departamento", ticket.departamento_nome),
        )
        for label, value in dimensions:
            if value and value.strip():
                values[label].add(value.strip())
    return {label: len(items) for label, items in values.items()}


def priority_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        name = translate_priority(ticket.prioridade)
        distribution[name] = distribution.get(name, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: item[0].casefold()))


def evolution_by_day(tickets: Iterable[Ticket], start: date, end: date) -> pd.DataFrame:
    opened: dict[date, int] = {}
    resolved: dict[date, int] = {}
    current = start
    while current <= end:
        opened[current] = 0
        resolved[current] = 0
        current += timedelta(days=1)

    for ticket in tickets:
        if ticket.data_abertura and start <= ticket.data_abertura.date() <= end:
            opened[ticket.data_abertura.date()] = opened.get(ticket.data_abertura.date(), 0) + 1
        if ticket.data_fechamento and start <= ticket.data_fechamento.date() <= end:
            resolved[ticket.data_fechamento.date()] = resolved.get(ticket.data_fechamento.date(), 0) + 1

    return pd.DataFrame(
        {
            "data": list(opened),
            "abertos": [opened[day] for day in opened],
            "resolvidos": [resolved.get(day, 0) for day in opened],
        }
    )


def backlog_by_day(tickets: Iterable[Ticket], start: date, end: date) -> pd.DataFrame:
    ticket_list = list(tickets)
    rows = []
    current = start
    while current <= end:
        cutoff = datetime.combine(current, time.max)
        backlog = sum(
            ticket.data_abertura is not None
            and ticket.data_abertura <= cutoff
            and (ticket.data_fechamento is None or ticket.data_fechamento > cutoff)
            for ticket in ticket_list
        )
        rows.append({"data": current, "backlog": backlog})
        current += timedelta(days=1)
    return pd.DataFrame(rows)


def resolution_rate(tickets: Iterable[Ticket]) -> float | None:
    ticket_list = list(tickets)
    resolved = count_resolved(ticket_list)
    open_count = count_open(ticket_list)
    denominator = resolved + open_count
    return round(resolved / denominator * 100, 1) if denominator else None


def executive_aging_summary(tickets: Iterable[Ticket], reference: date) -> dict[str, int]:
    ticket_list = list(tickets)
    ages = [age for ticket in ticket_list if (age := ticket_age_days(ticket, reference)) is not None]
    return {
        "backlog": len(ages),
        "backlog_30": sum(age > 30 for age in ages),
        "backlog_90": sum(age > 90 for age in ages),
        "backlog_180": sum(age > 180 for age in ages),
    }


def critical_backlog_count(tickets: Iterable[Ticket], reference: date) -> int:
    count = 0
    for ticket in tickets:
        if ticket.data_fechamento is not None:
            continue
        age = ticket_age_days(ticket, reference)
        critical_priority = translate_priority(ticket.prioridade).casefold() == "crítica"
        overdue = ticket.prazo is not None and ticket.prazo.date() < reference
        aged_over_180 = age is not None and age > 180
        if critical_priority or overdue or aged_over_180:
            count += 1
    return count


def health_score(tickets: Iterable[Ticket], reference: date) -> dict[str, str | None]:
    aging = executive_aging_summary(tickets, reference)
    satisfaction = average_satisfaction(tickets)

    if aging["backlog_180"] > 10:
        state = "Crítica"
    elif aging["backlog_90"] > 20:
        state = "Atenção"
    elif aging["backlog_180"] == 0:
        state = "Excelente" if satisfaction is not None and satisfaction >= 4.8 else "Dados insuficientes"
    elif 1 <= aging["backlog_180"] <= 10:
        state = "Boa"
    else:
        state = "Dados insuficientes"

    return {
        "estado": state,
        "satisfacao": f"{satisfaction:.1f}" if satisfaction is not None else None,
        "backlog_90": str(aging["backlog_90"]),
        "backlog_180": str(aging["backlog_180"]),
    }


def backlog_by_month(tickets: Iterable[Ticket], start: date, end: date) -> pd.DataFrame:
    ticket_list = list(tickets)
    rows = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        if month == 12:
            next_year, next_month = year + 1, 1
        else:
            next_year, next_month = year, month + 1
        month_end = date(next_year, next_month, 1) - timedelta(days=1)
        cutoff = datetime.combine(month_end, time.max)
        backlog = sum(
            ticket.data_abertura is not None
            and ticket.data_abertura <= cutoff
            and (ticket.data_fechamento is None or ticket.data_fechamento > cutoff)
            for ticket in ticket_list
        )
        rows.append({"mes": date(year, month, 1), "backlog": backlog})
        year, month = next_year, next_month
    return pd.DataFrame(rows)


def opened_closed_by_month(tickets: Iterable[Ticket], start: date, end: date) -> pd.DataFrame:
    ticket_list = list(tickets)
    opened: dict[date, int] = {}
    closed: dict[date, int] = {}
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        key = date(year, month, 1)
        opened[key] = 0
        closed[key] = 0
        if month == 12:
            year, month = year + 1, 1
        else:
            month += 1

    for ticket in ticket_list:
        if ticket.data_abertura and start <= ticket.data_abertura.date() <= end:
            key = date(ticket.data_abertura.year, ticket.data_abertura.month, 1)
            opened[key] = opened.get(key, 0) + 1
        if ticket.data_fechamento and start <= ticket.data_fechamento.date() <= end:
            key = date(ticket.data_fechamento.year, ticket.data_fechamento.month, 1)
            closed[key] = closed.get(key, 0) + 1

    return pd.DataFrame({
        "mes": list(opened),
        "abertos": [opened[key] for key in opened],
        "fechados": [closed[key] for key in closed],
    })


def category_status_heatmap(tickets: Iterable[Ticket]) -> pd.DataFrame:
    ticket_list = list(tickets)
    categories = sorted({
        ticket.categoria_nome.strip() if ticket.categoria_nome and ticket.categoria_nome.strip() else "Sem categoria"
        for ticket in ticket_list
        if ticket.data_fechamento is None
    }, key=str.casefold)
    statuses = sorted({
        ticket.status_nome.strip() if ticket.status_nome and ticket.status_nome.strip() else "Sem status"
        for ticket in ticket_list
        if ticket.data_fechamento is None
    }, key=str.casefold)
    categories = categories or ["Sem categoria"]
    statuses = statuses or ["Sem status"]
    values = pd.DataFrame(0, index=categories, columns=statuses)
    for ticket in ticket_list:
        if ticket.data_fechamento is not None:
            continue
        category = ticket.categoria_nome.strip() if ticket.categoria_nome and ticket.categoria_nome.strip() else "Sem categoria"
        status = ticket.status_nome.strip() if ticket.status_nome and ticket.status_nome.strip() else "Sem status"
        if category not in values.index:
            values.loc[category] = 0
        if status not in values.columns:
            values[status] = 0
        values.loc[category, status] += 1
    return values


def kpi_summary(tickets: Iterable[Ticket]) -> dict[str, int | float | dict[str, int] | str | None]:
    ticket_list = list(tickets)
    return {
        "abertos": count_open(ticket_list),
        "resolvidos": count_resolved(ticket_list),
        "backlog": count_open(ticket_list),
        "taxa_resolucao": resolution_rate(ticket_list),
        "tempo_medio_resolucao": average_resolution(ticket_list),
        "satisfacao": average_satisfaction(ticket_list),
        "sla": sla_distribution(ticket_list),
    }


def performance_summary(
    repository: Repository,
    filters: DashboardFilters,
) -> tuple[pd.DataFrame, dict[str, int]]:
    tickets = load_tickets(repository, filters)
    start = datetime.combine(filters.start_date, time.min)
    end = datetime.combine(filters.end_date, time.max)

    technicians = sorted(
        {ticket.tecnico_nome.strip() for ticket in tickets if ticket.tecnico_nome and ticket.tecnico_nome.strip()},
        key=str.casefold,
    )

    rows = []
    for technician in technicians:
        assigned = [ticket for ticket in tickets if ticket.tecnico_nome == technician]
        resolved = [ticket for ticket in assigned if ticket.data_fechamento is not None]
        resolution_times = [
            ticket.tempo_resolucao
            for ticket in resolved
            if ticket.tempo_resolucao is not None
        ]
        grades = [ticket.avaliacao_nota for ticket in assigned if ticket.avaliacao_nota is not None]

        rows.append(
            {
                "tecnico": technician,
                "chamados_atendidos": len(assigned),
                "chamados_resolvidos": len(resolved),
                "tempo_medio_resolucao": sum(resolution_times) / len(resolution_times) if resolution_times else None,
                "satisfacao": sum(grades) / len(grades) if grades else None,
                "chamados_primeira_interacao": 0,
                "interacoes_usuario": 0,
                "interacoes_agente": 0,
            }
        )

    with repository.session() as session:
        detail_rows = list(
            session.scalars(
                select(TicketDetail).where(
                    TicketDetail.first_reply_date >= start,
                    TicketDetail.first_reply_date <= end,
                )
            ).all()
        )
        reply_rows = list(
            session.scalars(
                select(TicketReply).where(TicketReply.date >= start, TicketReply.date <= end)
            ).all()
        )

    detail_ticket_ids = {detail.ticket_id for detail in detail_rows}
    reply_counts: dict[str, dict[str, int]] = {}
    reply_ticket_ids = {reply.ticket_id for reply in reply_rows}

    ticket_owner = {ticket.ticket_id: ticket.tecnico_nome for ticket in tickets}
    for reply in reply_rows:
        technician = ticket_owner.get(reply.ticket_id)
        if not technician:
            continue
        technician = technician.strip()
        counts = reply_counts.setdefault(technician, {"C": 0, "A": 0})
        if reply.sender_type in counts:
            counts[reply.sender_type] += 1

    first_interaction_counts: dict[str, int] = {}
    for ticket_id in detail_ticket_ids:
        technician = ticket_owner.get(ticket_id)
        if technician:
            technician = technician.strip()
            first_interaction_counts[technician] = first_interaction_counts.get(technician, 0) + 1

    for row in rows:
        counts = reply_counts.get(row["tecnico"], {"C": 0, "A": 0})
        row["chamados_primeira_interacao"] = first_interaction_counts.get(row["tecnico"], 0)
        row["interacoes_usuario"] = counts["C"]
        row["interacoes_agente"] = counts["A"]

    totals = {
        "chamados_primeira_interacao": len(detail_ticket_ids),
        "interacoes_usuario": sum(1 for reply in reply_rows if reply.sender_type == "C"),
        "interacoes_agente": sum(1 for reply in reply_rows if reply.sender_type == "A"),
    }
    if rows:
        frame = pd.DataFrame(rows)
    else:
        frame = pd.DataFrame(
            columns=[
                "tecnico",
                "chamados_atendidos",
                "chamados_resolvidos",
                "tempo_medio_resolucao",
                "satisfacao",
                "chamados_primeira_interacao",
                "interacoes_usuario",
                "interacoes_agente",
            ]
        )
    return frame, totals


def agent_interactions_by_day(
    repository: Repository,
    filters: DashboardFilters,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    tickets = load_tickets(repository, filters)
    ticket_owner = {
        ticket.ticket_id: ticket.tecnico_nome.strip()
        if ticket.tecnico_nome and ticket.tecnico_nome.strip()
        else "Sem técnico"
        for ticket in tickets
    }
    start = datetime.combine(filters.start_date, time.min)
    end = datetime.combine(filters.end_date, time.max)

    with repository.session() as session:
        replies = list(
            session.scalars(
                select(TicketReply).where(
                    TicketReply.sender_type == "A",
                    TicketReply.date >= start,
                    TicketReply.date <= end,
                    TicketReply.ticket_id.in_(list(ticket_owner)) if ticket_owner else TicketReply.ticket_id == "",
                )
            ).all()
        )

    counts: dict[date, dict[str, int]] = {}
    current = filters.start_date
    while current <= filters.end_date:
        counts[current] = {}
        current += timedelta(days=1)

    for reply in replies:
        technician = ticket_owner.get(reply.ticket_id, "Sem técnico")
        day = reply.date.date()
        counts.setdefault(day, {})
        counts[day][technician] = counts[day].get(technician, 0) + 1

    long_rows = []
    for day, technician_counts in counts.items():
        for technician, count in technician_counts.items():
            long_rows.append({"data": day, "tecnico": technician, "interacoes": count})

    technicians = sorted({row["tecnico"] for row in long_rows}, key=str.casefold)
    matrix = {"data": list(counts)}
    for technician in technicians:
        matrix[technician] = [
            counts[day].get(technician, 0)
            for day in counts
        ]
    daily = pd.DataFrame(matrix)
    table = pd.DataFrame(long_rows)
    if table.empty:
        table = pd.DataFrame(columns=["data", "tecnico", "interacoes"])
    return daily, table


def ranking(frame: pd.DataFrame, column: str, ascending: bool = False) -> pd.DataFrame:
    if frame.empty or column not in frame.columns:
        return frame
    return frame.dropna(subset=[column]).sort_values(column, ascending=ascending).head(10)

BOTTLENECK_CLASSES = (
    "Em andamento",
    "Stand-by",
    "Dependência de Terceiros",
    "Aguarda Cliente",
    "Compras",
)


def bottleneck_classification(status: str | None) -> str | None:
    """Classifica apenas os status críticos aprovados, sem inferir pelo assunto."""
    normalized = (status or "").strip().casefold()
    exact_matches = {
        "em andamento": "Em andamento",
        "stand-by": "Stand-by",
        "dependência de terceiros": "Dependência de Terceiros",
        "aguarda cliente": "Aguarda Cliente",
    }
    if normalized in exact_matches:
        return exact_matches[normalized]
    if normalized.startswith("compras - "):
        return "Compras"
    return None


def _bottleneck_as_date(value: datetime | date | None) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else None


def _bottleneck_is_open(ticket: Ticket) -> bool:
    situation = (ticket.situacao_nome or "").strip().casefold()
    return ticket.data_fechamento is None and situation not in {"finalizado", "cancelado"}


def _bottleneck_distinct(tickets: Iterable[Ticket]) -> list[Ticket]:
    unique: dict[str, Ticket] = {}
    for ticket in tickets:
        unique.setdefault(ticket.ticket_id, ticket)
    return list(unique.values())


def bottleneck_cohort(
    tickets: Iterable[Ticket], start: date, end: date, reference: date,
    selected_classes: Iterable[str] | None = None,
) -> list[Ticket]:
    """Filtra chamados abertos, elegíveis no período de abertura e classes selecionadas."""
    selected = {name.casefold() for name in selected_classes or ()}
    cohort = []
    for ticket in _bottleneck_distinct(tickets):
        opened = _bottleneck_as_date(ticket.data_abertura)
        if (
            not _bottleneck_is_open(ticket)
            or opened is None
            or opened > reference
            or not start <= opened <= end
        ):
            continue
        if selected and (bottleneck_classification(ticket.status_nome) or "").casefold() not in selected:
            continue
        cohort.append(ticket)
    return cohort


def bottleneck_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    """Volume por classe crítica, mantendo as cinco classes mesmo sem volume."""
    counts = dict.fromkeys(BOTTLENECK_CLASSES, 0)
    for ticket in _bottleneck_distinct(tickets):
        status_class = bottleneck_classification(ticket.status_nome)
        if status_class is not None:
            counts[status_class] += 1
    return counts


def _bottleneck_update_evidence(ticket: Ticket) -> datetime | date | None:
    if ticket.ultima_atualizacao is not None:
        return ticket.ultima_atualizacao
    return ticket.status_aplicado_em


def _bottleneck_valid_evidence(ticket: Ticket, reference: date) -> date | None:
    evidence = _bottleneck_as_date(_bottleneck_update_evidence(ticket))
    return evidence if evidence is not None and evidence <= reference else None


def stale_without_update(tickets: Iterable[Ticket], reference: date) -> list[Ticket]:
    """Retorna chamados abertos sem evidência válida de atualização até a referência."""
    return [
        ticket for ticket in _bottleneck_distinct(tickets)
        if _bottleneck_is_open(ticket) and _bottleneck_valid_evidence(ticket, reference) is None
    ]


def stale_over_15_days(tickets: Iterable[Ticket], reference: date) -> list[Ticket]:
    """Retorna chamados abertos cuja evidência válida tem ao menos 15 dias corridos."""
    threshold = reference - timedelta(days=15)
    return [
        ticket for ticket in _bottleneck_distinct(tickets)
        if _bottleneck_is_open(ticket)
        and (evidence := _bottleneck_valid_evidence(ticket, reference)) is not None
        and evidence <= threshold
    ]


def bottleneck_status_timing(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    """Calcula média, mediana e máximo de permanência nas classes críticas."""
    grouped: dict[str, list[int]] = {name: [] for name in BOTTLENECK_CLASSES}
    totals = dict.fromkeys(BOTTLENECK_CLASSES, 0)
    missing = dict.fromkeys(BOTTLENECK_CLASSES, 0)
    for ticket in _bottleneck_distinct(tickets):
        status_class = bottleneck_classification(ticket.status_nome)
        if status_class is None:
            continue
        totals[status_class] += 1
        applied = _bottleneck_as_date(ticket.status_aplicado_em)
        if applied is None or applied > reference:
            missing[status_class] += 1
            continue
        grouped[status_class].append((reference - applied).days)

    rows = []
    for status_class in BOTTLENECK_CLASSES:
        values = grouped[status_class]
        rows.append({
            "status": status_class,
            "chamados": totals[status_class],
            "com_tempo": len(values),
            "datas_ausentes": missing[status_class],
            "tempo_medio_dias": sum(values) / len(values) if values else None,
            "tempo_mediano_dias": float(pd.Series(values).median()) if values else None,
            "tempo_maximo_dias": max(values) if values else None,
        })
    return pd.DataFrame(rows, columns=[
        "status", "chamados", "com_tempo", "datas_ausentes", "tempo_medio_dias",
        "tempo_mediano_dias", "tempo_maximo_dias",
    ])


def bottleneck_summary(tickets: Iterable[Ticket], reference: date) -> dict[str, int | float | None]:
    """Resume índice, tempo médio e contagens de atualização da coorte informada."""
    ticket_list = _bottleneck_distinct(tickets)
    critical_count = sum(bottleneck_classification(ticket.status_nome) is not None for ticket in ticket_list)
    timing = bottleneck_status_timing(ticket_list, reference)
    total_timed = int(timing["com_tempo"].sum())
    weighted_mean = (
        sum(float(row.tempo_medio_dias) * int(row.com_tempo) for row in timing.itertuples() if pd.notna(row.tempo_medio_dias)) / total_timed
        if total_timed else None
    )
    return {
        "tickets_elegiveis": len(ticket_list),
        "tickets_criticos": critical_count,
        "indice_gargalo": critical_count / len(ticket_list) * 100 if ticket_list else None,
        "tempo_medio_status": weighted_mean,
        "sem_atualizacao": len(stale_without_update(ticket_list, reference)),
        "parados_mais_15_dias": len(stale_over_15_days(ticket_list, reference)),
    }


def bottleneck_ranking(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    """Ordena classes por volume, tempo médio e nome, sem inventar valores ausentes."""
    ticket_list = _bottleneck_distinct(tickets)
    counts = bottleneck_distribution(ticket_list)
    timing = bottleneck_status_timing(ticket_list, reference).set_index("status")
    stale_by_class = dict.fromkeys(BOTTLENECK_CLASSES, 0)
    for ticket in stale_over_15_days(ticket_list, reference):
        status_class = bottleneck_classification(ticket.status_nome)
        if status_class is not None:
            stale_by_class[status_class] += 1
    total = len(ticket_list)
    rows = [{
        "status": status_class,
        "chamados": counts[status_class],
        "indice_coorte": counts[status_class] / total * 100 if total else None,
        "tempo_medio_dias": timing.loc[status_class, "tempo_medio_dias"],
        "parados_mais_15_dias": stale_by_class[status_class],
    } for status_class in BOTTLENECK_CLASSES]
    return pd.DataFrame(rows).sort_values(
        ["chamados", "tempo_medio_dias", "status"],
        ascending=[False, False, True], na_position="last", ignore_index=True,
    )


def bottleneck_ticket_details(tickets: Iterable[Ticket], reference: date) -> pd.DataFrame:
    """Prepara detalhe de chamados, inclusive status não reconhecidos."""
    ticket_list = _bottleneck_distinct(tickets)
    without_update = {ticket.ticket_id for ticket in stale_without_update(ticket_list, reference)}
    over_15 = {ticket.ticket_id for ticket in stale_over_15_days(ticket_list, reference)}
    rows = []
    for ticket in ticket_list:
        applied = _bottleneck_as_date(ticket.status_aplicado_em)
        valid_applied = applied if applied is not None and applied <= reference else None
        rows.append({
            "protocolo": ticket.protocol or "",
            "assunto": ticket.assunto or "",
            "tecnico": _aging_dimension(ticket, "tecnico_nome", "Sem técnico"),
            "categoria": _aging_dimension(ticket, "categoria_nome", "Sem categoria"),
            "situacao": _aging_dimension(ticket, "situacao_nome", "Sem situação"),
            "status": _aging_dimension(ticket, "status_nome", "Sem status"),
            "classe_critica": bottleneck_classification(ticket.status_nome) or "Outros status",
            "abertura": ticket.data_abertura,
            "ultima_atualizacao": _bottleneck_update_evidence(ticket),
            "tempo_em_status_dias": (reference - valid_applied).days if valid_applied is not None else None,
            "sem_atualizacao": ticket.ticket_id in without_update,
            "parado_mais_15_dias": ticket.ticket_id in over_15,
        })
    return pd.DataFrame(rows, columns=[
        "protocolo", "assunto", "tecnico", "categoria", "situacao", "status", "classe_critica",
        "abertura", "ultima_atualizacao", "tempo_em_status_dias", "sem_atualizacao", "parado_mais_15_dias",
    ])


RH_CATEGORIES = (
    "Novo Funcionário",
    "Movimentação de Funcionário",
    "Desligamento de Funcionário",
)


def rh_category_classification(category: str | None) -> str | None:
    """Classifica somente as três categorias RH aprovadas."""
    normalized = (category or "").strip().casefold()
    exact = {name.casefold(): name for name in RH_CATEGORIES}
    return exact.get(normalized)


def _rh_as_date(value: datetime | date | None) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else None


def _rh_distinct(tickets: Iterable[Ticket]) -> list[Ticket]:
    unique: dict[str, Ticket] = {}
    for ticket in tickets:
        unique.setdefault(ticket.ticket_id, ticket)
    return list(unique.values())


def _rh_is_open(ticket: Ticket) -> bool:
    if ticket.data_fechamento is not None:
        return False
    for value in (ticket.situacao_nome, ticket.status_nome):
        if (value or "").strip().casefold() in {"finalizado", "cancelado"}:
            return False
    return True


def rh_cohort(tickets: Iterable[Ticket], start: date, end: date) -> list[Ticket]:
    """Chamados RH abertos cuja data de abertura pertence ao período."""
    cohort = []
    for ticket in _rh_distinct(tickets):
        opened = _rh_as_date(ticket.data_abertura)
        if (
            _rh_is_open(ticket)
            and rh_category_classification(ticket.categoria_nome) is not None
            and opened is not None
            and start <= opened <= end
        ):
            cohort.append(ticket)
    return cohort


def rh_closed_cohort(tickets: Iterable[Ticket], start: date, end: date) -> list[Ticket]:
    """Chamados RH fechados pela data_fechamento no período."""
    cohort = []
    for ticket in _rh_distinct(tickets):
        closed = _rh_as_date(ticket.data_fechamento)
        if (
            rh_category_classification(ticket.categoria_nome) is not None
            and closed is not None
            and start <= closed <= end
        ):
            cohort.append(ticket)
    return cohort


def _rh_field_value(custom_fields: dict | None, ticket_id: str, label: str) -> str | None:
    if not custom_fields:
        return None
    ticket_fields = custom_fields.get(ticket_id)
    if ticket_fields is None:
        return None

    normalized_label = label.strip().casefold()
    if isinstance(ticket_fields, dict):
        for field_label, value in ticket_fields.items():
            if str(field_label).strip().casefold() == normalized_label:
                if value is None:
                    return None
                text = str(value).strip()
                return text if text else None
    elif isinstance(ticket_fields, (list, tuple)):
        for item in ticket_fields:
            if isinstance(item, dict):
                field_label = item.get("label") or item.get("field_label")
                value = item.get("value")
            else:
                field_label = getattr(item, "label", None)
                value = getattr(item, "value", None)
            if str(field_label or "").strip().casefold() == normalized_label:
                if value is None:
                    return None
                text = str(value).strip()
                return text if text else None
    return None


def rh_pending_equipment(tickets: Iterable[Ticket], custom_fields: dict | None = None) -> list[Ticket]:
    """Conta chamados abertos de admissão ou movimentação com campo registrado."""
    pending = []
    for ticket in _rh_distinct(tickets):
        category = rh_category_classification(ticket.categoria_nome)
        if (
            _rh_is_open(ticket)
            and category in {"Novo Funcionário", "Movimentação de Funcionário"}
            and _rh_field_value(custom_fields, ticket.ticket_id, "Equipamento-Software") is not None
        ):
            pending.append(ticket)
    return pending


def rh_pending_accesses(tickets: Iterable[Ticket], custom_fields: dict | None = None) -> list[Ticket]:
    """Conta chamados abertos de admissão com acessos registrados."""
    pending = []
    for ticket in _rh_distinct(tickets):
        if (
            rh_category_classification(ticket.categoria_nome) == "Novo Funcionário"
            and _rh_is_open(ticket)
            and _rh_field_value(custom_fields, ticket.ticket_id, "Acessos Novo Funcionário") is not None
        ):
            pending.append(ticket)
    return pending


def rh_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    counts = dict.fromkeys(RH_CATEGORIES, 0)
    for ticket in _rh_distinct(tickets):
        category = rh_category_classification(ticket.categoria_nome)
        if category is not None:
            counts[category] += 1
    return counts


def rh_onboarding_timing(tickets: Iterable[Ticket], reference: date) -> dict[str, int | float | None]:
    """Média, mediana e máximo de tempos válidos; não calcula percentual SLA."""
    considered = 0
    insufficient = 0
    values: list[int] = []
    for ticket in _rh_distinct(tickets):
        if rh_category_classification(ticket.categoria_nome) is None:
            continue
        considered += 1
        opened = _rh_as_date(ticket.data_abertura)
        if opened is None:
            insufficient += 1
            continue
        if ticket.data_fechamento is None:
            end = reference
        else:
            end = _rh_as_date(ticket.data_fechamento)
        if end is None or opened > end or end > reference:
            insufficient += 1
            continue
        values.append((end - opened).days)
    return {
        "chamados_com_tempo": len(values),
        "dados_insuficientes": insufficient,
        "tempo_medio_dias": sum(values) / len(values) if values else None,
        "tempo_mediano_dias": float(pd.Series(values).median()) if values else None,
        "tempo_maximo_dias": max(values) if values else None,
    }


def rh_summary(
    tickets: Iterable[Ticket], reference: date, custom_fields: dict | None = None,
    closed_tickets: Iterable[Ticket] | None = None,
) -> dict[str, int | float | None]:
    ticket_list = _rh_distinct(tickets)
    distribution = rh_distribution(ticket_list)
    timing_tickets = list(ticket_list)
    if closed_tickets is not None:
        timing_tickets.extend(_rh_distinct(closed_tickets))
    timing = rh_onboarding_timing(timing_tickets, reference)
    return {
        "admissoes_abertas": distribution["Novo Funcionário"],
        "desligamentos_pendentes": distribution["Desligamento de Funcionário"],
        "equipamentos_pendentes": len(rh_pending_equipment(ticket_list, custom_fields)),
        "acessos_pendentes": len(rh_pending_accesses(ticket_list, custom_fields)),
        "tempo_medio_onboarding": timing["tempo_medio_dias"],
        "tempo_mediano_onboarding": timing["tempo_mediano_dias"],
        "tempo_maximo_onboarding": timing["tempo_maximo_dias"],
        "dados_insuficientes": timing["dados_insuficientes"],
    }


def _rh_month_starts(start: date, end: date) -> list[date]:
    current = date(start.year, start.month, 1)
    final = date(end.year, end.month, 1)
    months = []
    while current <= final:
        months.append(current)
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)
    return months


def rh_monthly_timeline(
    tickets: Iterable[Ticket], closed_tickets: Iterable[Ticket] | date | None = None,
    start: date | None = None, end: date | None = None,
) -> pd.DataFrame:
    """Série mensal por abertura e fechamento, preenchendo meses sem eventos com zero."""
    if isinstance(closed_tickets, date) and isinstance(start, date) and end is None:
        end = start
        start = closed_tickets
        closed_tickets = []
    if start is None or end is None:
        return pd.DataFrame(columns=[
            "mes", "admissoes_abertas", "desligamentos_abertos",
            "movimentacoes_abertas", "fechamentos",
        ])
    opened_counts = {month: dict.fromkeys(RH_CATEGORIES, 0) for month in _rh_month_starts(start, end)}
    closed_counts = {month: 0 for month in opened_counts}
    for ticket in _rh_distinct(tickets):
        opened = _rh_as_date(ticket.data_abertura)
        category = rh_category_classification(ticket.categoria_nome)
        if opened is not None and category is not None:
            month = date(opened.year, opened.month, 1)
            if month in opened_counts:
                opened_counts[month][category] += 1
    for ticket in _rh_distinct(closed_tickets):
        closed = _rh_as_date(ticket.data_fechamento)
        if closed is not None:
            month = date(closed.year, closed.month, 1)
            if month in closed_counts:
                closed_counts[month] += 1

    rows = []
    for month in _rh_month_starts(start, end):
        rows.append({
            "mes": month,
            "admissoes_abertas": opened_counts[month]["Novo Funcionário"],
            "desligamentos_abertos": opened_counts[month]["Desligamento de Funcionário"],
            "movimentacoes_abertas": opened_counts[month]["Movimentação de Funcionário"],
            "fechamentos": closed_counts[month],
        })
    return pd.DataFrame(rows, columns=[
        "mes", "admissoes_abertas", "desligamentos_abertos",
        "movimentacoes_abertas", "fechamentos",
    ])


def rh_ticket_details(
    tickets: Iterable[Ticket], custom_fields: dict | None = None
) -> pd.DataFrame:
    """Detalhamento recolhido do conjunto RH informado."""
    rows = []
    for ticket in _rh_distinct(tickets):
        category = rh_category_classification(ticket.categoria_nome)
        if category is None:
            continue
        equipment = _rh_field_value(custom_fields, ticket.ticket_id, "Equipamento-Software")
        accesses = _rh_field_value(custom_fields, ticket.ticket_id, "Acessos Novo Funcionário")
        rows.append({
            "protocolo": ticket.protocol or "",
            "assunto": ticket.assunto or "",
            "categoria": category,
            "tecnico": ticket.tecnico_nome or "Sem técnico",
            "departamento": ticket.departamento_nome or "Sem departamento",
            "situacao": ticket.situacao_nome or "Sem situação",
            "status": ticket.status_nome or "Sem status",
            "abertura": ticket.data_abertura,
            "fechamento": ticket.data_fechamento,
            "Equipamento-Software": equipment or "Não registrado",
            "Acessos Novo Funcionário": accesses or "Não registrado",
        })
    return pd.DataFrame(rows, columns=[
        "protocolo", "assunto", "categoria", "tecnico", "departamento", "situacao", "status",
        "abertura", "fechamento", "Equipamento-Software", "Acessos Novo Funcionário",
    ])
