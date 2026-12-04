import json
from datetime import datetime
from typing import Any


def _text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _nested(payload: dict[str, Any], *keys: str) -> dict[str, Any]:
    value = payload
    for key in keys:
        value = value.get(key, {}) if isinstance(value, dict) else {}
    return value if isinstance(value, dict) else {}


def _first(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in payload:
            return payload[key]
    return None


def _date(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        return None


def _float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _bool(value: Any) -> bool | None:
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        return value
    return str(value).lower() in ("1", "true", "sim", "yes")


def normalizar_ticket(payload: dict[str, Any]) -> dict[str, Any]:
    customer = _nested(payload, "customer")
    organization = customer.get("organization")
    organization = organization if isinstance(organization, dict) else {}
    operator = _nested(payload, "operator")
    category = _nested(payload, "category")
    department = _nested(payload, "departament")
    if not department:
        department = _nested(payload, "department")
    situation = _nested(payload, "situation")
    status = _nested(payload, "status")
    evaluation = _nested(payload, "evaluation")
    cost = _nested(payload, "cost")

    ticket_id = _first(payload, "id", "ticket_id")
    if ticket_id is None:
        raise ValueError("Chamado sem identificador id/ticket_id")

    return {
        "ticket_id": str(ticket_id).strip(),
        "protocol": _text(_first(payload, "protocol", "numero")),
        "assunto": _text(_first(payload, "subject", "assunto")),
        "mensagem": _text(_first(payload, "message", "mensagem")),
        "situacao_id": _text(situation.get("id", payload.get("situation_id"))),
        "situacao_nome": _text(situation.get("name", payload.get("situation_name"))),
        "situacao_aplicada_em": _date(situation.get("apply_date", payload.get("situation_apply_date"))),
        "status_id": _text(status.get("id", payload.get("status_id"))),
        "status_nome": _text(status.get("name", payload.get("status_name"))),
        "status_aplicado_em": _date(status.get("apply_date", payload.get("status_apply_date"))),
        "categoria_id": _text(category.get("id", payload.get("category_id"))),
        "categoria_nome": _text(category.get("name", payload.get("category_name"))),
        "departamento_id": _text(department.get("id", payload.get("departament_id", payload.get("department_id")))),
        "departamento_nome": _text(department.get("name", payload.get("departament_name", payload.get("department_name")))),
        "tecnico_id": _text(operator.get("id", payload.get("operator_id"))),
        "tecnico_nome": _text(operator.get("name", payload.get("operator_name"))),
        "cliente_id": _text(customer.get("id", payload.get("customer_id"))),
        "cliente_nome": _text(customer.get("name", payload.get("customer_name"))),
        "cliente_email": _text(customer.get("email", payload.get("customer_email"))),
        "organizacao_id": _text(organization.get("id", payload.get("organization_id"))),
        "organizacao_nome": _text(organization.get("name", payload.get("organization_name"))),
        "prioridade": _text(_first(payload, "priority", "prioridade")),
        "data_abertura": _date(_first(payload, "creation_date", "created_at", "data_abertura")),
        "prazo": _date(_first(payload, "deadline", "prazo")),
        "data_fechamento": _date(_first(payload, "end_date", "closed_at", "data_fechamento")),
        "ultima_atualizacao": _date(_first(payload, "last_update", "updated_at", "last_update_date")),
        "tempo_trabalho": _float(_first(payload, "work_time", "tempo_trabalho")),
        "tempo_decorrido": _float(_first(payload, "elapsed_time", "tempo_decorrido")),
        "custo_hora": _float(cost.get("hourly", payload.get("cost_hourly"))),
        "custo_hora_extra": _float(cost.get("overtime", payload.get("cost_overtime"))),
        "custo_final": _float(cost.get("total_final", payload.get("cost_total_final"))),
        "custo_gross": _float(cost.get("total_gross", payload.get("cost_total_gross"))),
        "avaliacao_problema_resolvido": _bool(evaluation.get("problem_solved", payload.get("evaluation_problem_solved"))),
        "avaliacao_nota": _float(evaluation.get("grade", payload.get("evaluation_grade"))),
        "dados_originais": json.dumps(payload, ensure_ascii=False, default=str),
    }


def normalizar_tecnico(payload: dict[str, Any]) -> dict[str, Any]:
    tecnico_id = _first(payload, "id", "operator_id", "tecnico_id")
    if tecnico_id is None:
        raise ValueError("Atendente sem identificador")
    return {
        "tecnico_id": str(tecnico_id),
        "nome": str(_first(payload, "name", "nome") or "Sem nome"),
        "equipe": _text(_first(payload, "department_name", "team", "equipe")),
        "ativo": bool(_first(payload, "active", "ativo") is not False),
    }


def normalizar_categoria(payload: dict[str, Any]) -> dict[str, Any]:
    categoria_id = _first(payload, "id", "category_id", "categoria_id")
    if categoria_id is None:
        raise ValueError("Categoria sem identificador")
    return {
        "categoria_id": str(categoria_id),
        "nome": str(_first(payload, "name", "nome") or "Sem nome"),
        "categoria_pai_id": _text(_first(payload, "parent_id", "category_parent_id", "categoria_pai_id")),
        "ativa": bool(_first(payload, "active", "ativa") is not False),
    }
