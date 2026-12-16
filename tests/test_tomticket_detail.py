import pytest

from services.tomticket import TomTicketClient, TomTicketError


def test_detail_request_uses_ticket_id_and_staggered_flag(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    requests = []

    def fake_get(path, params=None):
        requests.append((path, params))
        return {"data": {"id": "8d0bc8e9b539bbccf92089c83e3be360"}}

    monkeypatch.setattr(client, "_get", fake_get)

    detail = client.get_ticket_detail("8d0bc8e9b539bbccf92089c83e3be360")

    assert detail["id"] == "8d0bc8e9b539bbccf92089c83e3be360"
    assert requests == [(
        "/ticket/detail",
        {
            "ticket_id": "8d0bc8e9b539bbccf92089c83e3be360",
            "show_staggered_tickets": 1,
        },
    )]


def test_custom_field_endpoint_extracts_catalog(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    monkeypatch.setattr(client, "_get", lambda path: {"data": [{"id": "field-1", "label": "Tipo"}]})

    assert client.get_ticket_custom_fields() == [{"id": "field-1", "label": "Tipo"}]


def test_detail_rejects_missing_data(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    monkeypatch.setattr(client, "_get", lambda *args, **kwargs: {"success": True})

    with pytest.raises(TomTicketError, match="formato inválido"):
        client.get_ticket_detail("ticket-1")


def test_ticket_list_sends_page_after_filters(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    requests = []

    def fake_get(path, params=None):
        requests.append((path, params))
        return {"data": [{"id": "ticket-1"}], "next_page": None}

    monkeypatch.setattr(client, "_get", fake_get)

    assert list(client.iter_tickets(last_update_ge="2026-12-01 00:00:00-0300")) == [
        {"id": "ticket-1"}
    ]
    assert list(requests[0][1].items()) == [
        ("last_update_ge", "2026-12-01 00:00:00-0300"),
        ("page", 1),
    ]


def test_ticket_list_follows_all_pages(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    requested_pages = []
    pages = {
        1: {"data": [{"id": "ticket-1"}, {"id": "ticket-2"}], "next_page": 2},
        2: {"data": [{"id": "ticket-3"}, {"id": "ticket-4"}], "next_page": 3},
        3: {"data": [{"id": "ticket-5"}], "next_page": None},
    }

    def fake_get(path, params=None):
        requested_pages.append(params["page"])
        return pages[params["page"]]

    monkeypatch.setattr(client, "_get", fake_get)

    tickets = list(client.iter_tickets(page_size=2, last_update_ge="2026-12-01 00:00:00-0300"))

    assert [ticket["id"] for ticket in tickets] == [
        "ticket-1", "ticket-2", "ticket-3", "ticket-4", "ticket-5"
    ]
    assert requested_pages == [1, 2, 3]


def test_ticket_list_skips_duplicates_and_continues_pages(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    pages = {
        1: {"data": [{"id": "ticket-1"}, {"id": "ticket-2"}], "next_page": 2},
        2: {"data": [{"id": "ticket-2"}, {"id": "ticket-3"}], "next_page": 3},
        3: {"data": [{"id": "ticket-4"}], "next_page": None},
    }
    requested_pages = []

    def fake_get(_path, params=None):
        requested_pages.append(params["page"])
        return pages[params["page"]]

    monkeypatch.setattr(client, "_get", fake_get)

    tickets = list(client.iter_tickets(page_size=2))

    assert [ticket["id"] for ticket in tickets] == [
        "ticket-1", "ticket-2", "ticket-3", "ticket-4"
    ]
    assert requested_pages == [1, 2, 3]


def test_ticket_list_uses_pages_metadata_when_page_is_short(monkeypatch):
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret")
    pages = {
        1: {"data": [{"id": "ticket-1"}], "pages": 2},
        2: {"data": [{"id": "ticket-2"}], "pages": 2},
    }
    requested_pages = []

    def fake_get(_path, params=None):
        requested_pages.append(params["page"])
        return pages[params["page"]]

    monkeypatch.setattr(client, "_get", fake_get)

    tickets = list(client.iter_tickets(page_size=50))

    assert [ticket["id"] for ticket in tickets] == ["ticket-1", "ticket-2"]
    assert requested_pages == [1, 2]
