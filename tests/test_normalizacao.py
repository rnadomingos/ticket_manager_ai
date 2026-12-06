from services.normalizacao import normalizar_ticket


def test_normaliza_ticket_tomticket():
    payload = {
        "id": 123,
        "protocol": "2026-001",
        "subject": "ERP indisponível",
        "customer": {"id": 10, "name": "Maria", "email": "maria@example.com", "organization": {"id": 2, "name": "Acme"}},
        "operator": {"id": 7, "name": "João"},
        "category": {"id": 3, "name": "ERP"},
        "departament": {"id": 4, "name": "N1"},
        "situation": {"id": 3, "name": "Aguardando resposta"},
        "status": {"id": 8, "name": "Em atendimento"},
        "priority": 3,
        "creation_date": "2026-12-03 10:30:00",
        "evaluation": {"grade": 4.5, "problem_solved": True},
    }

    result = normalizar_ticket(payload)

    assert result["ticket_id"] == "123"
    assert result["protocol"] == "2026-001"
    assert result["tecnico_id"] == "7"
    assert result["categoria_nome"] == "ERP"
    assert result["cliente_email"] == "maria@example.com"
    assert result["avaliacao_nota"] == 4.5


def test_normaliza_situacao_e_status_por_description():
    payload = {
        "id": 124,
        "situation": {"id": 5, "description": "Finalizado"},
        "status": {"id": 9, "description": "Solucionado"},
    }

    result = normalizar_ticket(payload)

    assert result["situacao_nome"] == "Finalizado"
    assert result["status_nome"] == "Solucionado"


def test_normaliza_ticket_id_hash():
    payload = {"id": "8d0bc8e9b539bbccf92089c83e3be360", "subject": "Teste hash"}

    result = normalizar_ticket(payload)

    assert result["ticket_id"] == "8d0bc8e9b539bbccf92089c83e3be360"
