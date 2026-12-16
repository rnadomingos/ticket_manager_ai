from datetime import datetime, timezone

import pytest

from services.tomticket import TomTicketAuthError, TomTicketClient, TomTicketError


class FakeResponse:
    def __init__(self, status_code, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class FakeHttpClient:
    responses = []
    calls = 0

    def __init__(self, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def get(self, *_args, **_kwargs):
        type(self).calls += 1
        return type(self).responses.pop(0)


def setup_http(monkeypatch, responses):
    FakeHttpClient.responses = list(responses)
    FakeHttpClient.calls = 0
    monkeypatch.setattr("services.tomticket.httpx.Client", FakeHttpClient)


def test_429_retries_after_header(monkeypatch):
    setup_http(monkeypatch, [
        FakeResponse(429, headers={"Retry-After": "2"}),
        FakeResponse(200, payload={"data": []}),
    ])
    waits = []
    monkeypatch.setattr("services.tomticket.sleep", waits.append)
    client = TomTicketClient(
        "https://api.tomticket.com/v2.0",
        "secret-token",
        max_retries=1,
    )

    assert client._get("/ticket/list") == {"data": []}
    assert FakeHttpClient.calls == 2
    assert 2 in waits


def test_429_stops_after_configured_retry_limit(monkeypatch):
    setup_http(monkeypatch, [FakeResponse(429) for _ in range(3)])
    monkeypatch.setattr("services.tomticket.sleep", lambda _seconds: None)
    client = TomTicketClient(
        "https://api.tomticket.com/v2.0",
        "secret-token",
        max_retries=2,
        retry_base_seconds=0.01,
        retry_jitter_seconds=0,
    )

    with pytest.raises(TomTicketError, match="429") as error:
        client._get("/ticket/list")

    assert FakeHttpClient.calls == 3
    assert "secret-token" not in str(error.value)


def test_other_client_errors_are_not_retried(monkeypatch):
    setup_http(monkeypatch, [FakeResponse(400)])
    monkeypatch.setattr("services.tomticket.sleep", lambda _seconds: None)
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token")

    with pytest.raises(TomTicketError, match="HTTP 400"):
        client._get("/ticket/list")

    assert FakeHttpClient.calls == 1


@pytest.mark.parametrize("status_code", [401, 403])
def test_auth_errors_are_not_retried(monkeypatch, status_code):
    setup_http(monkeypatch, [FakeResponse(status_code)])
    monkeypatch.setattr("services.tomticket.sleep", lambda _seconds: None)
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token")

    with pytest.raises(TomTicketAuthError):
        client._get("/ticket/list")

    assert FakeHttpClient.calls == 1


def test_429_accepts_http_date_retry_after(monkeypatch):
    setup_http(monkeypatch, [
        FakeResponse(429, headers={"Retry-After": "Thu, 01 Jan 2026 00:00:05 GMT"}),
        FakeResponse(200, payload={"ok": True}),
    ])
    waits = []

    class FrozenDateTime:
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 1, 1, tzinfo=timezone.utc)

    monkeypatch.setattr("services.tomticket.datetime", FrozenDateTime)
    monkeypatch.setattr("services.tomticket.sleep", waits.append)
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token", max_retries=1)

    assert client._get("/ticket/list") == {"ok": True}
    assert 5 in waits


def test_invalid_retry_after_uses_bounded_backoff(monkeypatch):
    setup_http(monkeypatch, [
        FakeResponse(429, headers={"Retry-After": "-10"}),
        FakeResponse(200, payload={"ok": True}),
    ])
    waits = []
    monkeypatch.setattr("services.tomticket.sleep", waits.append)
    monkeypatch.setattr("services.tomticket.random.uniform", lambda _start, _end: 0.2)
    client = TomTicketClient(
        "https://api.tomticket.com/v2.0",
        "secret-token",
        max_retries=1,
        retry_base_seconds=1,
        retry_max_seconds=2,
        retry_jitter_seconds=0.25,
    )

    assert client._get("/ticket/list") == {"ok": True}
    assert 1.2 in waits


def test_retry_after_above_ceiling_aborts_without_retry(monkeypatch):
    setup_http(monkeypatch, [FakeResponse(429, headers={"Retry-After": "31"})])
    waits = []
    monkeypatch.setattr("services.tomticket.sleep", waits.append)
    client = TomTicketClient(
        "https://api.tomticket.com/v2.0",
        "secret-token",
        retry_max_seconds=30,
    )
    client.request_interval = 0

    with pytest.raises(TomTicketError, match="acima do limite"):
        client._get("/ticket/list")

    assert FakeHttpClient.calls == 1
    assert waits == []


def test_429_with_non_json_body_is_retried(monkeypatch):
    setup_http(monkeypatch, [
        FakeResponse(429, payload=ValueError("not json")),
        FakeResponse(200, payload={"ok": True}),
    ])
    monkeypatch.setattr("services.tomticket.sleep", lambda _seconds: None)
    client = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token", max_retries=1)

    assert client._get("/ticket/list") == {"ok": True}
    assert FakeHttpClient.calls == 2


def test_request_spacing_is_shared_between_client_instances(monkeypatch):
    setup_http(monkeypatch, [
        FakeResponse(200, payload={"ok": True}),
        FakeResponse(200, payload={"ok": True}),
    ])
    clock = [100.0]
    waits = []

    def fake_sleep(seconds):
        waits.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr("services.tomticket.monotonic", lambda: clock[0])
    monkeypatch.setattr("services.tomticket.sleep", fake_sleep)
    monkeypatch.setattr("services.tomticket.TomTicketClient._last_request_at", None)
    first = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token")
    second = TomTicketClient("https://api.tomticket.com/v2.0", "secret-token")

    first._get("/ticket/list")
    second._get("/custom_field/ticket/list")

    assert len(waits) == 1
    assert waits[0] == pytest.approx(1 / 3)
    assert FakeHttpClient.calls == 2


def test_client_rejects_rate_above_documented_limit():
    with pytest.raises(ValueError, match="entre 0 e 3"):
        TomTicketClient("https://api.tomticket.com/v2.0", "secret-token", requests_per_second=3.1)
