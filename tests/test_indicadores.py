from datetime import date, datetime

from database.models import Tecnico, Ticket, TicketDetail, TicketReply, TicketCustomFieldValue
from database.repository import Repository
from services.indicadores import (
    DashboardFilters,
    average_resolution,
    average_satisfaction,
    backlog_by_day,
    category_distribution,
    count_open,
    count_resolved,
    evolution_by_day,
    performance_summary,
    priority_distribution,
    ranking,
    sla_distribution,
    translate_priority,
    agent_interactions_by_day,
    aging_distribution,
    aging_dashboard_distribution,
    aging_dashboard_summary,
    aging_stacked_by_technician,
    aging_category_technician_heatmap,
    aging_ranking,
    aging_summary,
    ticket_age_days,
    without_recent_update,
    is_purchase_ticket,
    resolution_rate,
    executive_aging_summary,
    critical_backlog_count,
    health_score,
    backlog_by_month,
    opened_closed_by_month,
    category_status_heatmap,
    purchase_phase,
    purchase_distribution,
    purchase_cohort,
    purchase_summary,
    purchase_aging_distribution,
    purchase_phase_timing,
    load_filter_options,
    load_tickets,
    department_protocol_distribution,
    executive_entity_counts,
    sla_evaluations,
    sla_summary,
    sla_by_dimension,
    sla_monthly_trend,
    demand_cohort,
    demand_distribution,
    demand_pareto,
    demand_monthly_series,
    demand_monthly_growth,
    demand_summary,
)


def ticket(ticket_id: str, **values) -> Ticket:
    defaults = {"ticket_id": ticket_id, "assunto": "Teste", "situacao_nome": None}
    defaults.update(values)
    return Ticket(**defaults)


def test_basic_ticket_indicators_ignore_missing_values():
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2), tempo_resolucao=4, avaliacao_nota=8),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None, tempo_resolucao=None, avaliacao_nota=None),
        ticket("3", data_abertura=datetime(2026, 12, 3), data_fechamento=datetime(2026, 12, 4), tempo_resolucao=8, avaliacao_nota=10),
    ]

    assert count_open(tickets) == 1
    assert count_resolved(tickets) == 2
    assert average_resolution(tickets) == 6
    assert average_satisfaction(tickets) == 9


def test_distribution_and_fallbacks():
    tickets = [
        ticket("1", categoria_nome="ERP", prioridade="Alta", sla_status="Dentro"),
        ticket("2", categoria_nome=None, prioridade=None, sla_status=None),
    ]

    assert category_distribution(tickets) == {"ERP": 1, "Sem categoria": 1}
    assert priority_distribution(tickets) == {"Alta": 1, "Sem prioridade": 1}
    assert sla_distribution(tickets) == {"Dentro": 1}


def test_executive_category_department_and_entity_aggregations():
    tickets = [
        ticket(
            "1",
            protocol="P-1",
            cliente_nome="Cliente A",
            categoria_nome="ERP",
            departamento_nome="Operações",
        ),
        ticket(
            "2",
            protocol="P-1",
            cliente_nome=" Cliente A ",
            categoria_nome="ERP",
            departamento_nome="Operações",
        ),
        ticket(
            "3",
            protocol="P-2",
            cliente_nome="Cliente B",
            categoria_nome=None,
            departamento_nome=None,
        ),
        ticket(
            "4",
            protocol=" ",
            cliente_nome=" ",
            categoria_nome=" ",
            departamento_nome="",
        ),
    ]

    assert category_distribution(tickets) == {"ERP": 2, "Sem categoria": 2}
    assert department_protocol_distribution(tickets) == {
        "Operações": 1,
        "Sem departamento": 1,
    }
    assert executive_entity_counts(tickets) == {
        "Protocolo": 2,
        "Cliente": 2,
        "Categoria": 1,
        "Departamento": 1,
    }


def test_evolution_and_backlog_fill_empty_days():
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=None),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2)),
    ]

    evolution = evolution_by_day(tickets, date(2026, 12, 1), date(2026, 12, 3))
    assert evolution["abertos"].tolist() == [2, 0, 0]
    assert evolution["resolvidos"].tolist() == [0, 1, 0]

    backlog = backlog_by_day(tickets, date(2026, 12, 1), date(2026, 12, 3))
    assert backlog["backlog"].tolist() == [2, 1, 1]


def test_performance_counts_details_and_separates_replies(tmp_path):
    repository = Repository(tmp_path / "performance.db")

    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="1", assunto="ERP", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2), tempo_resolucao=3, avaliacao_nota=9),
            Ticket(ticket_id="2", assunto="Redes", tecnico_nome="Bruno", data_abertura=datetime(2026, 12, 1), data_fechamento=None),
        ])
        session.add(TicketDetail(ticket_id="1", first_reply_date=datetime(2026, 12, 1, 10)))
        session.add_all([
            TicketReply(ticket_id="1", reply_id="c1", sender_type="C", date=datetime(2026, 12, 1, 10)),
            TicketReply(ticket_id="1", reply_id="a1", sender_type="A", date=datetime(2026, 12, 1, 11)),
        ])
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))
    frame, totals = performance_summary(repository, filters)

    ana = frame.loc[frame["tecnico"] == "Ana"].iloc[0]
    assert ana["chamados_resolvidos"] == 1
    assert ana["chamados_primeira_interacao"] == 1
    assert ana["interacoes_usuario"] == 1
    assert ana["interacoes_agente"] == 1
    assert totals["interacoes_usuario"] == 1


def test_ranking_requires_available_values():
    frame = __import__("pandas").DataFrame([
        {"tecnico": "Ana", "tempo_medio_resolucao": 2, "satisfacao": 9, "chamados_resolvidos": 5},
        {"tecnico": "Bruno", "tempo_medio_resolucao": None, "satisfacao": None, "chamados_resolvidos": 2},
    ])

    assert ranking(frame, "tempo_medio_resolucao", ascending=True)["tecnico"].tolist() == ["Ana"]
    assert ranking(frame, "satisfacao")["tecnico"].tolist() == ["Ana"]
    assert ranking(frame, "chamados_resolvidos")["tecnico"].tolist() == ["Ana", "Bruno"]


def test_active_technician_options_are_separated(tmp_path):
    repository = Repository(tmp_path / "active-technicians.db")
    with repository.session() as session:
        session.add_all([
            Tecnico(tecnico_id="1", nome="Ana", ativo=True),
            Tecnico(tecnico_id="2", nome="Bruno", ativo=False),
            Ticket(ticket_id="1", tecnico_nome="Carlos", data_abertura=datetime(2026, 12, 1)),
        ])
        session.commit()

    options = load_filter_options(repository)

    assert options["tecnicos_ativos"] == ["Ana"]
    assert options["tecnicos_inativos"] == ["Bruno"]
    assert options["tecnicos_sem_cadastro"] == ["Carlos"]


def test_multiple_filters_use_or_within_and_across_dimensions(tmp_path):
    from services.indicadores import load_tickets

    repository = Repository(tmp_path / "multiple-filters.db")
    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="1", tecnico_nome="Ana", categoria_nome="ERP", situacao_nome="Em andamento", data_abertura=datetime(2026, 12, 1)),
            Ticket(ticket_id="2", tecnico_nome="Bruno", categoria_nome="ERP", situacao_nome="Em andamento", data_abertura=datetime(2026, 12, 2)),
            Ticket(ticket_id="3", tecnico_nome="Carlos", categoria_nome="Redes", situacao_nome="Finalizado", data_abertura=datetime(2026, 12, 3)),
        ])
        session.commit()

    filters = DashboardFilters(
        date(2026, 12, 1),
        date(2026, 12, 31),
        tecnicos=["Ana", "Bruno"],
        categorias=["ERP"],
        situacoes=["Em andamento"],
    )

    assert {ticket.ticket_id for ticket in load_tickets(repository, filters)} == {"1", "2"}


def test_technician_filter_only_includes_unassigned_with_explicit_option(tmp_path):
    # Blueprint 16 (seção 7.4): sem técnico só entra com a opção explícita
    # "Sem técnico" ou com seleção vazia; antes entrava sempre.
    repository = Repository(tmp_path / "unassigned.db")
    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="1", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 1)),
            Ticket(ticket_id="2", tecnico_nome=None, data_abertura=datetime(2026, 12, 2)),
            Ticket(ticket_id="3", tecnico_nome="   ", data_abertura=datetime(2026, 12, 3)),
            Ticket(ticket_id="4", tecnico_nome="Bruno", data_abertura=datetime(2026, 12, 4)),
        ])
        session.commit()

    tickets = load_tickets(repository, DashboardFilters(date(2026, 12, 1), date(2026, 12, 31), tecnicos=["Ana"]))
    assert {ticket.ticket_id for ticket in tickets} == {"1"}

    tickets = load_tickets(
        repository,
        DashboardFilters(date(2026, 12, 1), date(2026, 12, 31), tecnicos=["Ana", "Sem técnico"]),
    )
    assert {ticket.ticket_id for ticket in tickets} == {"1", "2", "3"}


def test_priority_translation():
    assert translate_priority("1") == "Baixa"
    assert translate_priority("2") == "Média"
    assert translate_priority("3") == "Alta"
    assert translate_priority("4") == "Crítica"


def test_purchase_classification_and_phases():
    by_category = ticket("1", categoria_nome="Orçamento/Indicação para compra")
    by_subject = ticket("2", assunto="Solicitação de compra de headset")
    by_status = ticket("3", status_nome="Compras - 5 Compra Efetivada")
    unknown = ticket("4", status_nome="Aguardando atualização")
    missing = ticket("5", assunto="ERP indisponível", status_nome=None)

    assert is_purchase_ticket(by_category)
    assert not is_purchase_ticket(by_subject)
    assert is_purchase_ticket(by_status)
    assert not is_purchase_ticket(unknown)
    assert not is_purchase_ticket(missing)
    assert purchase_phase(by_status) == "Compra Efetivada"
    assert purchase_phase(unknown) == "Sem fase definida"
    assert purchase_phase(missing) == "Sem fase definida"
    assert purchase_distribution([by_category, by_subject, by_status, unknown, missing]) == {
        "Compra Efetivada": 1,
        "Sem fase definida": 1,
    }


def test_purchase_cohort_summary_and_timing():
    open_ticket = ticket(
        "p1",
        categoria_nome="Orçamento/Indicação para compra",
        status_nome="Compras - 2 Cotação",
        data_abertura=datetime(2026, 12, 1),
        status_aplicado_em=datetime(2026, 12, 10),
        prazo=datetime(2026, 12, 18),
        ultima_atualizacao=datetime(2026, 12, 18),
    )
    closed_ticket = ticket(
        "p2",
        status_nome="Compras - 6 Recebido",
        data_abertura=datetime(2026, 11, 1),
        data_fechamento=datetime(2026, 12, 15),
    )

    reference = date(2026, 12, 19)
    open_cohort = purchase_cohort([open_ticket], date(2026, 12, 1), date(2026, 12, 31))
    closed_cohort = purchase_cohort(
        [closed_ticket], date(2026, 12, 1), date(2026, 12, 31), include_closed=True
    )
    summary = purchase_summary(open_cohort, reference)

    assert [item.ticket_id for item in open_cohort] == ["p1"]
    assert [item.ticket_id for item in closed_cohort] == ["p2"]
    assert summary["compras_abertas"] == 1
    assert summary["compras_vencidas"] == 1
    assert summary["age_medio"] == 18
    assert summary["tempo_medio_fase"] == 9

    aging = purchase_aging_distribution(open_cohort, reference)
    assert aging.to_dict("records") == [{"faixa": "16-30 dias", "chamados": 1}]

    timing = purchase_phase_timing(open_cohort, reference)
    assert timing.iloc[0]["fase"] == "Cotação"
    assert timing.iloc[0]["tempo_medio"] == 9


def test_ticket_aging_and_buckets():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 31), data_fechamento=None),
        ticket("2", data_abertura=datetime(2026, 12, 23), data_fechamento=None),
        ticket("3", data_abertura=datetime(2026, 12, 15), data_fechamento=None),
        ticket("4", data_abertura=datetime(2026, 11, 1), data_fechamento=None),
        ticket("5", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 1)),
    ]

    assert ticket_age_days(tickets[0], reference) == 0
    assert ticket_age_days(tickets[4], reference) is None
    assert aging_distribution(tickets, reference) == {
        "0-7 dias": 1,
        "8-15 dias": 1,
        "16-30 dias": 1,
        "31-60 dias": 1,
        "Mais de 60 dias": 0,
    }
    summary = aging_summary(tickets, reference)
    assert summary["idade_media"] == 21
    assert summary["idade_mediana"] == 12
    assert summary["idade_maxima"] == 60


def test_aging_dashboard_uses_approved_buckets_and_alert_precedence():
    reference = date(2026, 12, 31)
    ages = (0, 7, 8, 30, 31, 60, 61, 90, 91, 180, 181)
    tickets = [
        ticket(str(age), data_abertura=datetime(2026, 12, 31) - __import__("datetime").timedelta(days=age))
        for age in ages
    ]
    tickets.append(ticket("closed", data_abertura=datetime(2026, 1, 1), data_fechamento=datetime(2026, 12, 1)))
    tickets.append(ticket("missing"))

    assert aging_dashboard_distribution(tickets, reference) == {
        "0 a 7 dias": 2,
        "8 a 30 dias": 2,
        "31 a 60 dias": 2,
        "61 a 90 dias": 2,
        "91 a 180 dias": 2,
        "Acima de 180 dias": 1,
    }
    summary = aging_dashboard_summary(tickets, reference)
    assert summary["alerta_amarelo"] == 2
    assert summary["alerta_vermelho"] == 1


def test_aging_dashboard_groupings_heatmap_and_ranking():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("old", tecnico_nome="Ana", categoria_nome="ERP", data_abertura=datetime(2026, 6, 1)),
        ticket("attention", tecnico_nome="Ana", categoria_nome="ERP", data_abertura=datetime(2026, 9, 1)),
        ticket("unassigned", tecnico_nome=None, categoria_nome=None, data_abertura=datetime(2026, 12, 20)),
        ticket("closed", tecnico_nome="Bruno", categoria_nome="Redes", data_abertura=datetime(2026, 1, 1), data_fechamento=datetime(2026, 12, 1)),
    ]

    stacked = aging_stacked_by_technician(tickets, reference)
    assert stacked["tecnico"].tolist() == ["Ana", "Sem técnico"]
    assert stacked.loc[0, "Acima de 180 dias"] == 1
    assert stacked.loc[0, "91 a 180 dias"] == 1

    heatmap = aging_category_technician_heatmap(tickets, reference)
    critical = aging_category_technician_heatmap(tickets, reference, minimum_age=180)
    assert heatmap.loc["ERP", "Ana"] == 2
    assert critical.loc["ERP", "Ana"] == 1
    assert [item[0].ticket_id for item in aging_ranking(tickets, reference)] == ["old", "attention", "unassigned"]


def test_sla_evaluations_use_approved_targets_and_keep_open_tickets_in_progress():
    tickets = [
        ticket("ok", tecnico_nome="Ana", categoria_nome="ERP", data_abertura=datetime(2026, 12, 1, 8), data_fechamento=datetime(2026, 12, 3, 8)),
        ticket("violated", tecnico_nome="Bruno", categoria_nome="Redes", data_abertura=datetime(2026, 12, 1, 8), data_fechamento=datetime(2026, 12, 5, 9)),
        ticket("open", tecnico_nome=None, categoria_nome=None, data_abertura=datetime(2026, 12, 1, 8)),
        ticket("missing", data_abertura=None, data_fechamento=datetime(2026, 12, 2, 8)),
    ]
    replies = {
        "ok": datetime(2026, 12, 1, 12),
        "violated": datetime(2026, 12, 1, 13),
    }
    evaluations = sla_evaluations(tickets, replies, date(2026, 12, 1), date(2026, 12, 31))

    assert evaluations.loc[evaluations["ticket_id"] == "ok", "resultado_atendimento"].iloc[0] == "OK"
    assert evaluations.loc[evaluations["ticket_id"] == "ok", "resultado_resolucao"].iloc[0] == "OK"
    assert evaluations.loc[evaluations["ticket_id"] == "violated", "resultado_atendimento"].iloc[0] == "NOK"
    assert evaluations.loc[evaluations["ticket_id"] == "violated", "resultado_resolucao"].iloc[0] == "NOK"
    assert evaluations.loc[evaluations["ticket_id"] == "open", "resultado_atendimento"].iloc[0] == "Em curso"
    assert evaluations.loc[evaluations["ticket_id"] == "open", "resultado_resolucao"].iloc[0] == "Em curso"

    summary = sla_summary(evaluations, "resultado_resolucao")
    assert summary["avaliados"] == 2
    assert summary["percentual"] == 50
    assert summary["em_curso"] == 1
    assert summary["dados_insuficientes"] == 1


def test_sla_grouping_and_trend_use_event_dates():
    tickets = [
        ticket("one", tecnico_nome="Ana", categoria_nome="ERP", data_abertura=datetime(2026, 11, 30, 22), data_fechamento=datetime(2026, 12, 2, 8)),
        ticket("two", tecnico_nome="Ana", categoria_nome="ERP", data_abertura=datetime(2026, 12, 1, 8), data_fechamento=datetime(2026, 12, 5, 9)),
    ]
    evaluations = sla_evaluations(
        tickets,
        {"one": datetime(2026, 12, 1, 1), "two": datetime(2026, 12, 1, 12)},
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    grouped = sla_by_dimension(evaluations, "tecnico")
    trend = sla_monthly_trend(evaluations)

    assert grouped.loc[0, "atendimento_avaliados"] == 2
    assert grouped.loc[0, "resolucao_avaliados"] == 2
    assert set(trend["tipo"]) == {"sla_atendimento", "sla_resolucao"}
    assert set(trend["mes"]) == {date(2026, 12, 1)}


def test_demand_cohort_distribution_pareto_and_growth():
    tickets = [
        ticket("1", categoria_nome="ERP", departamento_nome="TI", cliente_nome="Maria", data_abertura=datetime(2026, 1, 10)),
        ticket("2", categoria_nome="ERP", departamento_nome="TI", cliente_nome="Maria", data_abertura=datetime(2026, 1, 20), data_fechamento=datetime(2026, 2, 1)),
        ticket("3", categoria_nome=None, departamento_nome=None, cliente_nome=None, data_abertura=datetime(2026, 2, 10)),
        ticket("4", categoria_nome="Redes", data_abertura=datetime(2025, 12, 31)),
        ticket("5", categoria_nome="Redes", data_abertura=None),
    ]
    cohort = demand_cohort(tickets, date(2026, 1, 1), date(2026, 2, 28))
    distribution = demand_distribution(cohort, "categoria_nome", "Sem categoria")
    pareto = demand_pareto(cohort)
    growth = demand_monthly_growth(cohort, date(2026, 1, 1), date(2026, 2, 28))
    summary = demand_summary(cohort, date(2026, 1, 1), date(2026, 2, 28))

    assert [item.ticket_id for item in cohort] == ["1", "2", "3"]
    assert distribution == {"ERP": 2, "Sem categoria": 1}
    assert pareto["acumulado"].tolist() == [2 / 3 * 100, 100.0]
    assert growth["volume"].tolist() == [2, 1]
    assert growth["crescimento"].tolist() == [None, -50.0]
    assert summary["categoria_lider"] == "ERP"
    assert summary["crescimento_mensal"] == -50.0


def test_demand_monthly_series_keeps_top_categories_and_other_total():
    tickets = [
        ticket("a", categoria_nome="A", data_abertura=datetime(2026, 1, 1)),
        ticket("b", categoria_nome="A", data_abertura=datetime(2026, 2, 1)),
        ticket("c", categoria_nome="B", data_abertura=datetime(2026, 1, 2)),
        ticket("d", categoria_nome="C", data_abertura=datetime(2026, 2, 2)),
    ]
    series = demand_monthly_series(tickets, date(2026, 1, 1), date(2026, 2, 28), top_limit=1)

    assert set(series["categoria"]) == {"A", "Outras categorias"}
    assert series.groupby("mes")["volume"].sum().tolist() == [2, 2]


def test_without_recent_update_uses_last_update_or_status_fallback():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=None, ultima_atualizacao=datetime(2026, 12, 20)),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None, status_aplicado_em=datetime(2026, 12, 10)),
        ticket("3", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 20), ultima_atualizacao=datetime(2026, 12, 1)),
    ]

    assert without_recent_update(tickets, reference, 7) == 2


def test_agent_interactions_by_day(tmp_path):
    repository = Repository(tmp_path / "interactions.db")

    with repository.session() as session:
        session.add(Ticket(ticket_id="1", assunto="ERP", tecnico_nome="Ana", data_abertura=datetime(2026, 12, 1)))
        session.add_all([
            TicketReply(ticket_id="1", reply_id="a1", sender_type="A", date=datetime(2026, 12, 2, 10)),
            TicketReply(ticket_id="1", reply_id="a2", sender_type="A", date=datetime(2026, 12, 2, 11)),
        ])
        session.commit()

    filters = DashboardFilters(date(2026, 12, 1), date(2026, 12, 3))
    daily, table = agent_interactions_by_day(repository, filters)

    assert "Ana" in daily.columns
    assert daily.loc[daily["data"] == date(2026, 12, 2), "Ana"].iloc[0] == 2
    assert table["interacoes"].sum() == 2


def test_executive_resolution_and_aging_rules():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 10)),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None),
        ticket("3", data_abertura=datetime(2026, 10, 1), data_fechamento=None),
    ]

    assert resolution_rate(tickets) == 33.3
    assert executive_aging_summary(tickets, reference) == {
        "backlog": 2,
        "backlog_30": 1,
        "backlog_90": 1,
        "backlog_180": 0,
    }


def test_critical_backlog_combines_priority_deadline_and_age():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", data_abertura=datetime(2026, 12, 1), prioridade="4"),
        ticket("2", data_abertura=datetime(2026, 12, 1), prazo=datetime(2026, 12, 30)),
        ticket("3", data_abertura=datetime(2026, 6, 1), prioridade="2"),
        ticket("4", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 2), prioridade="4"),
    ]

    assert critical_backlog_count(tickets, reference) == 3


def test_health_score_precedence_and_fallback():
    critical = [ticket("1", data_abertura=datetime(2026, 1, 1), data_fechamento=None) for _ in range(11)]
    assert health_score(critical, date(2026, 12, 31))["estado"] == "Crítica"

    attention = [ticket(str(i), data_abertura=datetime(2026, 10, 1), data_fechamento=None) for i in range(21)]
    assert health_score(attention, date(2026, 12, 31))["estado"] == "Atenção"

    excellent = [ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=datetime(2026, 12, 31), avaliacao_nota=5)]
    assert health_score(excellent, date(2026, 12, 31))["estado"] == "Excelente"

    insufficient = [ticket("1", data_abertura=datetime(2026, 12, 1), data_fechamento=None, avaliacao_nota=None)]
    assert health_score(insufficient, date(2026, 12, 31))["estado"] == "Dados insuficientes"


def test_monthly_backlog_events_and_category_status_heatmap():
    tickets = [
        ticket("1", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 10), categoria_nome="ERP", status_nome="Finalizado"),
        ticket("2", data_abertura=datetime(2026, 12, 1), data_fechamento=None, categoria_nome="ERP", status_nome="Em andamento"),
    ]

    monthly_backlog = backlog_by_month(tickets, date(2026, 11, 1), date(2026, 12, 31))
    assert monthly_backlog["backlog"].tolist() == [1, 1]

    monthly_events = opened_closed_by_month(tickets, date(2026, 11, 1), date(2026, 12, 31))
    assert monthly_events["abertos"].tolist() == [1, 1]
    assert monthly_events["fechados"].tolist() == [0, 1]

    heatmap = category_status_heatmap(tickets)
    assert heatmap.loc["ERP", "Em andamento"] == 1

from services.indicadores import (
    bottleneck_classification,
    bottleneck_cohort,
    bottleneck_distribution,
    bottleneck_ranking,
    bottleneck_status_timing,
    bottleneck_summary,
    stale_over_15_days,
    stale_without_update,
)


def test_bottleneck_classification_normalizes_only_approved_statuses():
    assert bottleneck_classification(" Stand-by ") == "Stand-by"
    assert bottleneck_classification("DEPENDÊNCIA DE TERCEIROS") == "Dependência de Terceiros"
    assert bottleneck_classification(" aguarda cliente ") == "Aguarda Cliente"
    assert bottleneck_classification("EM ANDAMENTO") == "Em andamento"
    assert bottleneck_classification(" compras - 2 Cotação ") == "Compras"
    assert bottleneck_classification("Compras - 5 Compra Efetivada") == "Compras"
    assert bottleneck_classification("Compras -") is None
    assert bottleneck_classification("Aguardando cliente") is None
    assert bottleneck_classification(None) is None


def test_bottleneck_cohort_filters_open_period_and_selected_class():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("open", data_abertura=datetime(2026, 12, 1), status_nome="Stand-by"),
        ticket("closed", data_abertura=datetime(2026, 12, 2), data_fechamento=datetime(2026, 12, 3), status_nome="Em andamento"),
        ticket("finished", data_abertura=datetime(2026, 12, 4), situacao_nome=" Finalizado ", status_nome="Aguarda Cliente"),
        ticket("cancelled", data_abertura=datetime(2026, 12, 5), situacao_nome="cancelado", status_nome="Compras - fase"),
        ticket("outside", data_abertura=datetime(2026, 11, 30), status_nome="Em andamento"),
        ticket("future", data_abertura=datetime(2027, 1, 1), status_nome="Em andamento"),
        ticket("missing", data_abertura=None, status_nome="Em andamento"),
        ticket("other", data_abertura=datetime(2026, 12, 8), status_nome="Status novo"),
    ]

    assert [item.ticket_id for item in bottleneck_cohort(tickets, date(2026, 12, 1), reference, reference)] == ["open", "other"]
    assert [item.ticket_id for item in bottleneck_cohort(tickets, date(2026, 12, 1), reference, reference, ["stand-by"])] == ["open"]


def test_bottleneck_index_distribution_and_zero_denominator():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("1", status_nome="Stand-by"),
        ticket("2", status_nome=" compras - 2 cotação "),
        ticket("3", status_nome="Status desconhecido"),
    ]
    summary = bottleneck_summary(tickets, reference)

    assert summary["tickets_elegiveis"] == 3
    assert summary["tickets_criticos"] == 2
    assert abs(summary["indice_gargalo"] - 200 / 3) < 1e-10
    assert bottleneck_distribution(tickets) == {
        "Em andamento": 0,
        "Stand-by": 1,
        "Dependência de Terceiros": 0,
        "Aguarda Cliente": 0,
        "Compras": 1,
    }
    assert bottleneck_summary([], reference)["indice_gargalo"] is None


def test_bottleneck_status_timing_excludes_missing_and_future_dates():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("one", status_nome="Stand-by", status_aplicado_em=datetime(2026, 12, 21)),
        ticket("two", status_nome="Stand-by", status_aplicado_em=datetime(2026, 12, 11)),
        ticket("missing", status_nome="Stand-by", status_aplicado_em=None),
        ticket("future", status_nome="Stand-by", status_aplicado_em=datetime(2027, 1, 1)),
        ticket("other", status_nome="in progress", status_aplicado_em=datetime(2026, 1, 1)),
    ]
    timing = bottleneck_status_timing(tickets, reference).set_index("status")

    standby = timing.loc["Stand-by"]
    assert standby["chamados"] == 4
    assert standby["com_tempo"] == 2
    assert standby["datas_ausentes"] == 2
    assert standby["tempo_medio_dias"] == 15
    assert standby["tempo_mediano_dias"] == 15
    assert standby["tempo_maximo_dias"] == 20
    assert timing.loc["Em andamento", "chamados"] == 0


def test_stale_ticket_evidence_fallback_and_15_day_boundary():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("fallback-old", status_aplicado_em=datetime(2026, 12, 16)),
        ticket("fallback-new", status_aplicado_em=datetime(2026, 12, 17)),
        ticket("updated-old", ultima_atualizacao=datetime(2026, 12, 1), status_aplicado_em=datetime(2026, 12, 30)),
        ticket("updated-new", ultima_atualizacao=datetime(2026, 12, 30), status_aplicado_em=datetime(2026, 12, 1)),
        ticket("missing", status_aplicado_em=None, ultima_atualizacao=None),
        ticket("future", ultima_atualizacao=datetime(2027, 1, 1), status_aplicado_em=datetime(2026, 12, 1)),
        ticket("closed", data_fechamento=datetime(2026, 12, 20), ultima_atualizacao=None),
    ]

    assert {item.ticket_id for item in stale_without_update(tickets, reference)} == {"missing", "future"}
    assert {item.ticket_id for item in stale_over_15_days(tickets, reference)} == {"fallback-old", "updated-old"}
    details = bottleneck_summary(tickets, reference)
    assert details["sem_atualizacao"] == 2
    assert details["parados_mais_15_dias"] == 2


def test_bottleneck_ranking_breaks_ties_by_mean_then_alphabetical():
    reference = date(2026, 12, 31)
    tickets = [
        ticket("b1", status_nome="Stand-by", status_aplicado_em=datetime(2026, 12, 1)),
        ticket("b2", status_nome="Aguarda Cliente", status_aplicado_em=datetime(2026, 12, 1)),
        ticket("a1", status_nome="Compras - fase", status_aplicado_em=datetime(2026, 12, 21)),
    ]

    ranking = bottleneck_ranking(tickets, reference)
    assert ranking["status"].tolist() == ["Aguarda Cliente", "Stand-by", "Compras", "Dependência de Terceiros", "Em andamento"]
    assert ranking["chamados"].tolist() == [1, 1, 1, 0, 0]


from services.indicadores import (
    RH_CATEGORIES,
    rh_category_classification,
    rh_closed_cohort,
    rh_cohort,
    rh_distribution,
    rh_monthly_timeline,
    rh_onboarding_timing,
    rh_pending_accesses,
    rh_pending_equipment,
    rh_summary,
    rh_ticket_details,
)


def test_rh_exact_categories_aliases_and_cohort_rules():
    tickets = [
        ticket("admission", categoria_nome=" Novo Funcionário ", data_abertura=datetime(2026, 12, 2)),
        ticket("movement", categoria_nome="MOVIMENTAÇÃO DE FUNCIONÁRIO", data_abertura=datetime(2026, 12, 3)),
        ticket("exit", categoria_nome="Desligamento de Funcionário", data_abertura=datetime(2026, 12, 4)),
        ticket("alias", categoria_nome="Novo Colaborador", data_abertura=datetime(2026, 12, 5)),
        ticket("finished", categoria_nome="Novo Funcionário", situacao_nome=" Finalizado ", data_abertura=datetime(2026, 12, 6)),
        ticket("cancelled", categoria_nome="Novo Funcionário", status_nome="Cancelado", data_abertura=datetime(2026, 12, 7)),
        ticket("closed", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 8), data_fechamento=datetime(2026, 12, 9)),
        ticket("outside", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 11, 30)),
    ]

    assert RH_CATEGORIES == ("Novo Funcionário", "Movimentação de Funcionário", "Desligamento de Funcionário")
    assert rh_category_classification(" novo funcionário ") == "Novo Funcionário"
    assert rh_category_classification("Novo Colaborador") is None
    assert rh_category_classification("Novo Colaborador (Elo Editora)") is None

    cohort = rh_cohort(tickets, date(2026, 12, 1), date(2026, 12, 31))
    assert [item.ticket_id for item in cohort] == ["admission", "movement", "exit"]
    assert rh_distribution(cohort) == {
        "Novo Funcionário": 1,
        "Movimentação de Funcionário": 1,
        "Desligamento de Funcionário": 1,
    }


def test_rh_closed_cohort_uses_closing_date_and_timeline_has_zero_months():
    tickets = [
        ticket("open", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 11, 1)),
        ticket("closed-dec", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 11, 1), data_fechamento=datetime(2026, 12, 20)),
        ticket("closed-move", categoria_nome="Movimentação de Funcionário", data_abertura=datetime(2026, 10, 1), data_fechamento=datetime(2026, 12, 21)),
        ticket("closed-out", categoria_nome="Desligamento de Funcionário", data_abertura=datetime(2026, 10, 1), data_fechamento=datetime(2027, 1, 2)),
    ]

    closed = rh_closed_cohort(tickets, date(2026, 12, 1), date(2026, 12, 31))
    assert {item.ticket_id for item in closed} == {"closed-dec", "closed-move"}

    timeline = rh_monthly_timeline([tickets[0]], closed, date(2026, 10, 1), date(2026, 12, 31))
    assert timeline["mes"].tolist() == [date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)]
    assert timeline["fechamentos"].tolist() == [0, 0, 2]


def test_rh_pending_fields_count_tickets_not_items_and_require_open_status():
    tickets = [
        ticket("admission", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 1)),
        ticket("movement", categoria_nome="Movimentação de Funcionário", data_abertura=datetime(2026, 12, 2)),
        ticket("closed", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 3), data_fechamento=datetime(2026, 12, 4)),
        ticket("finished", categoria_nome="Novo Funcionário", situacao_nome="Finalizado", data_abertura=datetime(2026, 12, 5)),
    ]
    fields = {
        "admission": {"Equipamento-Software": "Notebook, celular", "Acessos Novo Funcionário": "Email, ERP"},
        "movement": {"Equipamento-Software": "Notebook"},
        "closed": {"Equipamento-Software": "Notebook", "Acessos Novo Funcionário": "Email"},
        "finished": {"Acessos Novo Funcionário": "Email"},
    }

    assert {item.ticket_id for item in rh_pending_equipment(tickets, fields)} == {"admission", "movement"}
    assert {item.ticket_id for item in rh_pending_accesses(tickets, fields)} == {"admission"}


def test_rh_timing_separates_valid_and_insufficient_and_never_uses_admission_field():
    tickets = [
        ticket("open", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 21)),
        ticket("closed", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 10), data_fechamento=datetime(2026, 12, 20)),
        ticket("missing", categoria_nome="Movimentação de Funcionário", data_abertura=None),
        ticket("invalid", categoria_nome="Desligamento de Funcionário", data_abertura=datetime(2026, 12, 30), data_fechamento=datetime(2026, 12, 20)),
    ]
    timing = rh_onboarding_timing(tickets, date(2026, 12, 31))

    assert timing["chamados_com_tempo"] == 2
    assert timing["dados_insuficientes"] == 2
    assert timing["tempo_medio_dias"] == 10
    assert timing["tempo_mediano_dias"] == 10
    assert timing["tempo_maximo_dias"] == 10


def test_rh_summary_details_and_repository_custom_field_loading(tmp_path):
    repository = Repository(tmp_path / "rh.db")
    with repository.session() as session:
        session.add_all([
            Ticket(ticket_id="one", protocol="P-1", categoria_nome="Novo Funcionário", data_abertura=datetime(2026, 12, 1)),
            Ticket(ticket_id="two", protocol="P-2", categoria_nome="Desligamento de Funcionário", data_abertura=datetime(2026, 12, 2)),
        ])
        session.add_all([
            TicketCustomFieldValue(ticket_id="one", field_id="eq", contexto="open", label="Equipamento-Software", value="Notebook, celular"),
            TicketCustomFieldValue(ticket_id="one", field_id="access", contexto="open", label="Acessos Novo Funcionário", value="Email, ERP"),
        ])
        session.commit()

    from sqlalchemy import select
    with repository.session() as session:
        rows = list(session.scalars(select(TicketCustomFieldValue)))
    fields = {}
    for row in rows:
        fields.setdefault(row.ticket_id, {})[row.label] = row.value

    tickets = rh_cohort(load_tickets(repository, DashboardFilters(date(2026, 12, 1), date(2026, 12, 31))), date(2026, 12, 1), date(2026, 12, 31))
    summary = rh_summary(tickets, date(2026, 12, 31), fields)
    assert summary["admissoes_abertas"] == 1
    assert summary["desligamentos_pendentes"] == 1
    assert summary["equipamentos_pendentes"] == 1
    assert summary["acessos_pendentes"] == 1

    details = rh_ticket_details(tickets, fields)
    assert details.loc[details["protocolo"] == "P-1", "Equipamento-Software"].iloc[0] == "Notebook, celular"

