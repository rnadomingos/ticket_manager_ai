from typing import Any, Iterator

import httpx
from time import monotonic, sleep


class TomTicketError(RuntimeError):
    pass


class TomTicketAuthError(TomTicketError):
    pass


class TomTicketClient:
    def __init__(self, api_url: str, token: str, timeout: float = 30.0):
        self.base_url = api_url.rstrip("/")
        self.timeout = timeout
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        self._last_request = 0.0

    def iter_tickets(self, page_size: int = 50, **filters: Any) -> Iterator[dict[str, Any]]:
        page = 1
        seen: set[Any] = set()

        while True:
            params = {"page": page, **filters}
            data = self._get("/ticket/list", params=params)
            items = self._extract_items(data)

            if not items:
                return

            yield_count = 0
            for item in items:
                if not isinstance(item, dict):
                    continue
                identity = item.get("id") or item.get("ticket_id") or item.get("protocol")
                if identity is not None:
                    if identity in seen:
                        return
                    seen.add(identity)
                yield item
                yield_count += 1

            if yield_count == 0 or len(items) < page_size:
                return
            page += 1

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        elapsed = monotonic() - self._last_request
        if elapsed < 1 / 3:
            sleep(1 / 3 - elapsed)
        self._last_request = monotonic()
        try:
            with httpx.Client(timeout=self.timeout, headers=self._headers) as client:
                response = client.get(f"{self.base_url}{path}", params=params)
        except httpx.HTTPError as exc:
            raise TomTicketError("Falha de comunicação com a API TomTicket") from exc

        if response.status_code in (401, 403):
            raise TomTicketAuthError("Credencial da API TomTicket inválida")
        if response.status_code >= 400:
            raise TomTicketError(f"API TomTicket retornou HTTP {response.status_code}")

        try:
            return response.json()
        except ValueError as exc:
            raise TomTicketError("Resposta da API TomTicket não é JSON válido") from exc

    @staticmethod
    def _extract_items(payload: Any) -> list[Any]:
        if isinstance(payload, list):
            return payload
        if not isinstance(payload, dict):
            return []

        for key in ("tickets", "data", "results", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return value

        if "ticket" in payload and isinstance(payload["ticket"], list):
            return payload["ticket"]
        return []
