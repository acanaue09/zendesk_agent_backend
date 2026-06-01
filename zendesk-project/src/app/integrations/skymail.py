from __future__ import annotations

import base64
import hashlib
import hmac
import json
from collections.abc import Callable
from typing import Any

import httpx


class SkymailConfigError(RuntimeError):
    pass


class SkymailLookupError(RuntimeError):
    pass


CUSTOMER_TYPE_ALIASES = {
    "revenda": "revenda",
    "reseller": "revenda",
    "revenue": "revenda",
    "basic": "basic",
    "top account": "top account",
    "top_account": "top account",
    "topaccount": "top account",
    "corporate": "corporate",
}


class SkymailClient:
    def __init__(
        self,
        base_url: str | None = None,
        api_token: str | None = None,
        username: str | None = None,
        password: str | None = None,
        private_key_base64: str | None = None,
        timeout: float | None = None,
        get: Callable[..., Any] | None = None,
        post: Callable[..., Any] | None = None,
    ) -> None:
        loaded_settings = None
        if (
            base_url is None
            or api_token is None
            or username is None
            or password is None
            or private_key_base64 is None
            or timeout is None
        ):
            from src.app.core.settings import settings

            loaded_settings = settings

        loaded_base_url = (
            base_url if base_url is not None else loaded_settings.SKYMAIL_BASE_URL
        )
        self.base_url = (
            (loaded_base_url or "https://api.skymail.net.br/v1").strip().rstrip("/")
        )
        self.api_token = (
            api_token if api_token is not None else loaded_settings.SKYMAIL_API_TOKEN
        )
        self.username = (
            username if username is not None else loaded_settings.SKYMAIL_USERNAME
        )
        self.password = (
            password if password is not None else loaded_settings.SKYMAIL_PASSWORD
        )
        self.private_key_base64 = (
            private_key_base64
            if private_key_base64 is not None
            else loaded_settings.SKYMAIL_PRIVATE_KEY_BASE64
        )
        self.timeout = (
            timeout
            if timeout is not None
            else float(loaded_settings.HTTP_TIMEOUT_SECONDS)
        )
        self._get = get or self._httpx_get
        self._post = post or self._httpx_post

        if not self.base_url:
            raise SkymailConfigError("Skymail settings are incomplete.")

    def get_customer(self, customer_id: int) -> dict[str, Any]:
        response = self._get(
            f"{self.base_url}/client/{customer_id}",
            headers=self._auth_headers(),
            timeout=self.timeout,
        )
        if response.status_code in {401, 403}:
            raise SkymailLookupError(
                f"Skymail authentication failed with HTTP {response.status_code}."
            )
        response.raise_for_status()

        payload = response.json()
        if payload.get("success") is False:
            raise SkymailLookupError(
                payload.get("message") or "Skymail returned an unsuccessful response."
            )

        customer = self._extract_customer(payload)
        if not customer:
            raise SkymailLookupError("Customer not found in Skymail response.")

        return customer

    def identify_customer_type(self, customer: dict[str, Any]) -> str:
        for value in self._walk_values(customer):
            normalized = str(value).strip().lower().replace("-", " ").replace("_", " ")
            compact = normalized.replace(" ", "")
            for alias, customer_type in CUSTOMER_TYPE_ALIASES.items():
                if normalized == alias or compact == alias.replace(" ", ""):
                    return customer_type

        raise SkymailLookupError("Customer type was not found in the Skymail response.")

    def _auth_headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        token = self.api_token or self._generate_api_token()
        headers["Authorization"] = f"Bearer {token}"
        return headers

    def _generate_api_token(self) -> str:
        if not self.username or not self.password or not self.private_key_base64:
            raise SkymailConfigError("Skymail settings are incomplete.")

        response = self._post(
            f"{self.base_url}/auth/login",
            data={"username": self.username, "password": self.password},
            headers={"Accept": "application/json", "Cache-Control": "no-cache"},
            timeout=self.timeout,
        )
        if response.status_code in {401, 403}:
            raise SkymailLookupError(
                f"Skymail login failed with HTTP {response.status_code}."
            )
        response.raise_for_status()

        payload = response.json()
        if payload.get("success") is False:
            raise SkymailLookupError(
                payload.get("message")
                or "Skymail login returned an unsuccessful response."
            )

        jti = payload.get("data", {}).get("jti")
        if not jti:
            raise SkymailLookupError("Skymail login did not return a JTI.")

        return self._encode_jwt({"jti": jti}, self.private_key_base64)

    @staticmethod
    def _encode_jwt(payload: dict[str, Any], secret_base64: str) -> str:
        header = {"alg": "HS256", "typ": "JWT"}
        signing_input = ".".join(
            [
                SkymailClient._base64url_json(header),
                SkymailClient._base64url_json(payload),
            ]
        )
        secret = base64.b64decode(secret_base64)
        signature = hmac.new(
            secret, signing_input.encode("ascii"), hashlib.sha256
        ).digest()
        return f"{signing_input}.{SkymailClient._base64url(signature)}"

    @staticmethod
    def _base64url_json(value: dict[str, Any]) -> str:
        encoded = json.dumps(value, separators=(",", ":")).encode("utf-8")
        return SkymailClient._base64url(encoded)

    @staticmethod
    def _base64url(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")

    @staticmethod
    def _extract_customer(payload: Any) -> dict[str, Any]:
        if isinstance(payload, dict):
            for key in ("customer", "client", "data", "result"):
                value = payload.get(key)
                if isinstance(value, dict):
                    return value
            return payload
        return {}

    def _walk_values(self, value: Any) -> list[Any]:
        if isinstance(value, dict):
            values: list[Any] = []
            for item in value.values():
                values.extend(self._walk_values(item))
            return values
        if isinstance(value, list):
            values = []
            for item in value:
                values.extend(self._walk_values(item))
            return values
        return [value]

    @staticmethod
    def _httpx_get(*args: Any, **kwargs: Any) -> httpx.Response:
        return httpx.get(*args, **kwargs)

    @staticmethod
    def _httpx_post(*args: Any, **kwargs: Any) -> httpx.Response:
        return httpx.post(*args, **kwargs)
