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


def default_filters(today: date | None = None) -> DashboardFilters:
    end = today or date.today()
    return DashboardFilters(start_date=end - timedelta(days=29), end_date=end)


def load_tickets(repository: Repository, filters: DashboardFilters) -> list[Ticket]:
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
            technician_conditions = [Ticket.tecnico_nome.in_(tecnicos)]
            technician_conditions.append(
                Ticket.tecnico_nome.is_(None)
                | (func.trim(Ticket.tecnico_nome) == "")
            )
            statement = statement.where(
                technician_conditions[0] | technician_conditions[1]
            )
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
        return list(session.scalars(statement).all())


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
    subject = (ticket.assunto or "").strip().casefold()
    status = (ticket.status_nome or "").strip().casefold()

    if any(category == item.casefold() for item in PURCHASE_CATEGORIES):
        return True
    if status.startswith("compras -"):
        return True
    if any(keyword.casefold() in subject for keyword in PURCHASE_KEYWORDS):
        return True
    if any(keyword.casefold() in status for keyword in PURCHASE_STATUS_KEYWORDS):
        return True
    return False


def purchase_phase(ticket: Ticket) -> str:
    status = (ticket.status_nome or "").strip()
    for prefix, phase in PURCHASE_STATUS_PHASES:
        if status.casefold().startswith(prefix.casefold()):
            return phase
    if status:
        return "Outros status"
    return "Status não informado"


def purchase_distribution(tickets: Iterable[Ticket]) -> dict[str, int]:
    distribution: dict[str, int] = {}
    for ticket in tickets:
        if not is_purchase_ticket(ticket):
            continue
        phase = purchase_phase(ticket)
        distribution[phase] = distribution.get(phase, 0) + 1
    return dict(sorted(distribution.items(), key=lambda item: item[0].casefold()))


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
