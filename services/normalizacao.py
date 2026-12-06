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
        "situacao_nome": _text(situation.get("description", situation.get("name", payload.get("situation_name", payload.get("situation_description"))))),
        "situacao_aplicada_em": _date(situation.get("apply_date", payload.get("situation_apply_date"))),
        "status_id": _text(status.get("id", payload.get("status_id"))),
        "status_nome": _text(status.get("description", status.get("name", payload.get("status_name", payload.get("status_description"))))),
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


def normalizar_definicoes_campos(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    definitions = []
    for payload in payloads:
        field_id = _first(payload, "id", "field_id")
        if field_id is None:
            raise ValueError("Campo personalizado sem identificador")
        field_type = _first(payload, "type")
        try:
            normalized_type = int(field_type) if field_type is not None else None
        except (TypeError, ValueError):
            normalized_type = None
        options = _first(payload, "values", "options")
        operation = _first(payload, "operation")
        definitions.append({
            "field_id": str(field_id),
            "label": str(_first(payload, "label", "name") or ""),
            "type": normalized_type,
            "options_json": json.dumps(options, ensure_ascii=False) if options is not None else None,
            "operation_json": json.dumps(operation, ensure_ascii=False) if operation is not None else None,
        })
    return definitions


def normalizar_detalhe_ticket(payload: dict[str, Any]) -> dict[str, Any]:
    ticket_id = _first(payload, "id", "ticket_id")
    if ticket_id is None:
        raise ValueError("Detalhe do chamado sem identificador")

    if not isinstance(payload.get("custom_fields"), dict):
        raise ValueError("Campos personalizados do detalhe em formato inválido")
    custom_fields = payload["custom_fields"]
    field_values = []
    for context in ("open", "closed", "evaluation"):
        entries = custom_fields.get(context, [])
        if not isinstance(entries, list):
            raise ValueError(f"Lista de campos personalizados inválida no contexto {context}")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"Campo personalizado inválido no contexto {context}")
            field_id = _first(entry, "id", "field_id")
            if field_id is None:
                raise ValueError(f"Campo personalizado sem identificador no contexto {context}")
            value = entry.get("value")
            field_values.append({
                "field_id": str(field_id),
                "contexto": context,
                "label": _text(entry.get("label")),
                "value": _text(value),
            })

    replies = payload.get("replies")
    if not isinstance(replies, list):
        raise ValueError("Lista de respostas do chamado em formato inválido")
    normalized_replies = []
    for reply in replies:
        if not isinstance(reply, dict):
            raise ValueError("Resposta do chamado em formato inválido")
        reply_id = _first(reply, "id", "reply_id")
        sender_type = reply.get("sender_type")
        reply_date = _date(reply.get("date"))
        if reply_id is None or sender_type not in ("C", "A") or reply_date is None:
            raise ValueError("Resposta sem ID, tipo de remetente válido ou data")
        normalized_replies.append({
            "reply_id": str(reply_id),
            "sender_type": sender_type,
            "date": reply_date,
        })

    staggered = payload.get("staggered")
    if not isinstance(staggered, list):
        raise ValueError("Lista de chamados escalonados em formato inválido")
    normalized_staggered = []
    for item in staggered:
        if not isinstance(item, dict):
            raise ValueError("Chamado escalonado em formato inválido")
        staggered_id = _first(item, "id", "ticket_id")
        if staggered_id is None:
            raise ValueError("Chamado escalonado sem identificador")
        normalized_staggered.append({
            "staggered_ticket_id": str(staggered_id),
            "protocol": _text(item.get("protocol")),
            "subject": _text(_first(item, "subject", "assunto")),
        })

    value_by_field = {
        (field["field_id"], field["value"].strip().casefold())
        for field in field_values
        if field["value"] is not None
    }

    return {
        "ticket_id": str(ticket_id).strip(),
        "first_reply_date": _date(payload.get("first_reply_date")),
        "parent_ticket_id": _text(payload.get("parent_ticket_id")),
        "tipo_infra": ("57b34346b2d53ddde5cce3517e302655", "sim") in value_by_field,
        "tipo_sistema": ("a2f82c81cd0878f01f40878754641372", "sim") in value_by_field,
        "custom_field_values": field_values,
        "replies": normalized_replies,
        "staggered_tickets": normalized_staggered,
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
