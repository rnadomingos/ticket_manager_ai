from services.normalizacao import normalizar_detalhe_ticket, normalizar_definicoes_campos


def test_normaliza_campos_interacoes_e_escalonamentos():
    result = normalizar_detalhe_ticket({
        "id": "ticket-123",
        "first_reply_date": "2026-02-01 10:15:00",
        "parent_ticket_id": "parent-1",
        "custom_fields": {
            "open": [
                {"id": "57b34346b2d53ddde5cce3517e302655", "label": "Tipo Infra", "value": "Sim"},
                {"id": "a2f82c81cd0878f01f40878754641372", "label": "Tipo Sistema", "value": "Não"},
            ],
            "closed": [],
            "evaluation": [],
        },
        "replies": [
            {"id": "reply-user", "sender_type": "C", "date": "2026-02-01 10:10:00", "message": "não persistir"},
            {"id": "reply-agent", "sender_type": "A", "date": "2026-02-01 10:15:00", "message": "não persistir"},
        ],
        "staggered": [{"id": "ticket-child", "protocol": 1234, "subject": "Escalonado"}],
    })

    assert result["ticket_id"] == "ticket-123"
    assert result["tipo_infra"] is True
    assert result["tipo_sistema"] is False
    assert [reply["sender_type"] for reply in result["replies"]] == ["C", "A"]
    assert result["replies"][0]["date"].isoformat() == "2026-02-01T10:10:00"
    assert "message" not in result["replies"][0]
    assert result["staggered_tickets"][0]["staggered_ticket_id"] == "ticket-child"


def test_normaliza_catalogo_campos_sem_payload_bruto():
    result = normalizar_definicoes_campos([
        {
            "id": "field-1",
            "label": "Tipo Infra",
            "type": 3,
            "options": ["Sim", "Não"],
            "operation": {"open": True},
        }
    ])

    assert result[0]["field_id"] == "field-1"
    assert result[0]["label"] == "Tipo Infra"
    assert result[0]["options_json"] == '["Sim", "Não"]'
    assert "payload" not in result[0]
