import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import isfinite
from threading import Lock
from time import monotonic, sleep
from typing import Any, Iterator

import httpx


class TomTicketError(RuntimeError):
    pass


class TomTicketAuthError(TomTicketError):
    pass


class TomTicketRateLimitError(TomTicketError):
    pass


class TomTicketClient:
    _rate_limit_lock = Lock()
    _last_request_at: float | None = None

    def __init__(
        self,
        api_url: str,
        token: str,
        timeout: float = 30.0,
        max_retries: int = 5,
        retry_base_seconds: float = 1.0,
        retry_max_seconds: float = 30.0,
        retry_jitter_seconds: float = 0.25,
        requests_per_second: float = 3.0,
    ):
        if max_retries < 0:
            raise ValueError("max_retries deve ser não negativo")
        if retry_base_seconds <= 0 or retry_max_seconds <= 0:
            raise ValueError("Os limites de backoff devem ser positivos")
        if retry_jitter_seconds < 0:
            raise ValueError("retry_jitter_seconds deve ser não negativo")
        if requests_per_second <= 0 or requests_per_second > 3:
            raise ValueError("requests_per_second deve estar entre 0 e 3")
        self.base_url = api_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_base_seconds = retry_base_seconds
        self.retry_max_seconds = retry_max_seconds
        self.retry_jitter_seconds = retry_jitter_seconds
        self.request_interval = 1 / requests_per_second
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    def iter_tickets(self, page_size: int = 50, **filters: Any) -> Iterator[dict[str, Any]]:
        page = 1
        seen: set[Any] = set()

        while True:
            params = {**filters, "page": page}
            data = self._get("/ticket/list", params=params)
            items = self._extract_items(data)

            for item in items:
                if not isinstance(item, dict):
                    raise TomTicketError("Item da lista de chamados em formato inválido")
                identity = item.get("id") or item.get("ticket_id") or item.get("protocol")
                if identity is not None:
                    if identity in seen:
                        continue
                    seen.add(identity)
                yield item

            if isinstance(data, dict):
                if "next_page" in data:
                    next_page = data["next_page"]
                    if next_page is None:
                        return
                    try:
                        next_page = int(next_page)
                    except (TypeError, ValueError) as exc:
                        raise TomTicketError("Metadado next_page inválido na resposta da API") from exc
                    if next_page <= page:
                        raise TomTicketError("Metadado next_page não avança a paginação")
                    page = next_page
                    continue

                total_pages = data.get("pages")
                if total_pages is not None:
                    try:
                        total_pages = int(total_pages)
                    except (TypeError, ValueError) as exc:
                        raise TomTicketError("Metadado pages inválido na resposta da API") from exc
                    if page >= total_pages:
                        return
                    page += 1
                    continue

            if not items or len(items) < page_size:
                return
            page += 1

    def get_ticket_detail(self, ticket_id: str) -> dict[str, Any]:
        payload = self._get(
            "/ticket/detail",
            params={"ticket_id": ticket_id, "show_staggered_tickets": 1},
        )
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
            raise TomTicketError("Resposta de detalhe do chamado em formato inválido")
        return payload["data"]

    def get_ticket_custom_fields(self) -> list[dict[str, Any]]:
        payload = self._get("/custom_field/ticket/list")
        items = self._extract_items(payload)
        if not all(isinstance(item, dict) for item in items):
            raise TomTicketError("Resposta do catálogo de campos personalizados em formato inválido")
        return items

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        retries = 0
        while True:
            try:
                response = self._send_get(path, params)
            except httpx.HTTPError as exc:
                raise TomTicketError("Falha de comunicação com a API TomTicket") from exc

            if response.status_code in (401, 403):
                raise TomTicketAuthError("Credencial da API TomTicket inválida")
            if response.status_code == 429:
                if retries >= self.max_retries:
                    raise TomTicketRateLimitError(
                        f"API TomTicket retornou HTTP 429 após {retries + 1} tentativa(s)"
                    )
                retry_after = self._retry_after_seconds(response.headers.get("Retry-After"))
                if retry_after is not None:
                    if retry_after > self.retry_max_seconds:
                        raise TomTicketRateLimitError(
                            "API TomTicket solicitou Retry-After acima do limite configurado"
                        )
                    wait_seconds = retry_after
                else:
                    backoff = self.retry_base_seconds * (2**retries)
                    jitter = random.uniform(0, self.retry_jitter_seconds)
                    wait_seconds = min(backoff + jitter, self.retry_max_seconds)
                sleep(wait_seconds)
                retries += 1
                continue
            if response.status_code >= 400:
                raise TomTicketError(f"API TomTicket retornou HTTP {response.status_code}")

            try:
                payload = response.json()
            except ValueError as exc:
                raise TomTicketError("Resposta da API TomTicket não é JSON válido") from exc

            if isinstance(payload, dict) and (payload.get("error") is True or payload.get("success") is False):
                raise TomTicketError("API TomTicket informou falha na operação")
            return payload

    def _send_get(self, path: str, params: dict[str, Any] | None):
        with self._rate_limit_lock:
            now = monotonic()
            if self._last_request_at is not None:
                elapsed = now - self._last_request_at
                if elapsed < self.request_interval:
                    sleep(self.request_interval - elapsed)
            self.__class__._last_request_at = monotonic()
            with httpx.Client(timeout=self.timeout, headers=self._headers) as client:
                return client.get(f"{self.base_url}{path}", params=params)

    @staticmethod
    def _retry_after_seconds(value: str | None) -> float | None:
        if not value:
            return None
        try:
            seconds = float(value)
            if not isfinite(seconds) or seconds < 0:
                return None
            return seconds
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
            except (TypeError, ValueError, OverflowError):
                return None
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            return max((retry_at - datetime.now(timezone.utc)).total_seconds(), 0.0)

    @staticmethod
    def _extract_items(payload: Any) -> list[Any]:
        if isinstance(payload, list):
            return payload
        if not isinstance(payload, dict):
            raise TomTicketError("Resposta da API TomTicket em formato inválido")

        for key in ("tickets", "data", "results", "items"):
            if key in payload:
                value = payload[key]
                if isinstance(value, list):
                    return value
                raise TomTicketError("Lista de registros da API TomTicket em formato inválido")

        if "ticket" in payload:
            value = payload["ticket"]
            if isinstance(value, list):
                return value
            raise TomTicketError("Lista de chamados da API TomTicket em formato inválido")
        raise TomTicketError("Resposta da API TomTicket não contém uma lista de registros")
