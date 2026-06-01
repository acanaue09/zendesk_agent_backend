from __future__ import annotations

import base64
from collections.abc import Callable
from typing import Any

import httpx


class ZendeskConfigError(RuntimeError):
    pass


def get_auth_header() -> dict[str, str]:
    from src.app.core.settings import settings

    auth_str = f"{settings.ZENDESK_EMAIL}/token:{settings.ZENDESK_API_TOKEN}"
    encoded = base64.b64encode(auth_str.encode()).decode()

    return {
        "Authorization": f"Basic {encoded}",
        "Content-Type": "application/json",
    }


async def test_connection() -> None:
    from src.app.core.settings import settings

    url = f"{settings.ZENDESK_BASE_URL.rstrip('/')}/api/v2/users/me.json"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=get_auth_header())

    print("STATUS:", response.status_code)
    print("BODY:", response.text)


class ZendeskClient:
    def __init__(
        self,
        base_url: str | None = None,
        email: str | None = None,
        api_credential: str | None = None,
        timeout: float = 15.0,
        get: Callable[..., Any] | None = None,
        put: Callable[..., Any] | None = None,
    ) -> None:
        loaded_settings = None
        if base_url is None or email is None or api_credential is None:
            from src.app.core.settings import settings

            loaded_settings = settings

        self.base_url = (
            base_url if base_url is not None else loaded_settings.ZENDESK_BASE_URL
        ).rstrip("/")
        self.email = email if email is not None else loaded_settings.ZENDESK_EMAIL
        self.api_credential = (
            api_credential
            if api_credential is not None
            else loaded_settings.ZENDESK_API_TOKEN
        )
        self.timeout = timeout
        self._get = get or self._httpx_get
        self._put = put or self._httpx_put

        if not self.base_url or not self.email or not self.api_credential:
            raise ZendeskConfigError("Zendesk settings are incomplete.")

    def search_open_activation_tickets(self) -> list[dict[str, Any]]:
        query = 'type:ticket status:open group:"Ativação"'
        return self._search_tickets(query)

    def search_new_activation_tickets(self) -> list[dict[str, Any]]:
        query = 'type:ticket status:new group:"Ativação"'
        return self._search_tickets(query)

    def get_ticket(self, ticket_id: int) -> dict[str, Any]:
        payload = self._get_json(f"{self.base_url}/api/v2/tickets/{ticket_id}.json")
        return payload.get("ticket", {})

    def get_ticket_comments(self, ticket_id: int) -> list[dict[str, Any]]:
        payload = self._get_json(
            f"{self.base_url}/api/v2/tickets/{ticket_id}/comments.json"
        )
        return payload.get("comments", [])

    def get_ticket_audits(self, ticket_id: int) -> list[dict[str, Any]]:
        url = f"{self.base_url}/api/v2/tickets/{ticket_id}/audits.json"
        audits: list[dict[str, Any]] = []

        while url:
            payload = self._get_json(url)
            audits.extend(payload.get("audits", []))
            url = payload.get("next_page")

        return audits

    def get_user(self, user_id: int) -> dict[str, Any]:
        payload = self._get_json(f"{self.base_url}/api/v2/users/{user_id}.json")
        return payload.get("user", {})

    def show_ticket_after_macro(self, ticket_id: int, macro_id: int) -> dict[str, Any]:
        payload = self._get_json(
            f"{self.base_url}/api/v2/tickets/{ticket_id}/macros/{macro_id}/apply.json"
        )
        return payload.get("result", {}).get("ticket", {})

    def update_ticket(
        self, ticket_id: int, ticket_payload: dict[str, Any]
    ) -> dict[str, Any]:
        response = self._put(
            f"{self.base_url}/api/v2/tickets/{ticket_id}.json",
            headers=self._auth_headers(),
            json={"ticket": ticket_payload},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def _search_tickets(self, query: str) -> list[dict[str, Any]]:
        url = f"{self.base_url}/api/v2/search.json"
        tickets: list[dict[str, Any]] = []
        params: dict[str, str] | None = {"query": query}

        while url:
            response = self._get(
                url,
                headers=self._auth_headers(),
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            tickets.extend(payload.get("results", []))
            url = payload.get("next_page")
            params = None

        return tickets

    def _get_json(self, url: str) -> dict[str, Any]:
        response = self._get(
            url,
            headers=self._auth_headers(),
            params=None,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def _auth_headers(self) -> dict[str, str]:
        credentials = f"{self.email}/token:{self.api_credential}".encode("utf-8")
        encoded_credentials = base64.b64encode(credentials).decode("ascii")
        return {
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _httpx_get(*args: Any, **kwargs: Any) -> Any:
        return httpx.get(*args, **kwargs)

    @staticmethod
    def _httpx_put(*args: Any, **kwargs: Any) -> Any:
        return httpx.put(*args, **kwargs)


def get_open_activation_tickets() -> list[dict[str, Any]]:
    return ZendeskClient().search_open_activation_tickets()
